"""Scoring rules for the due-diligence verdict.

The rubric is an API-data adaptation of the four gates in the
token-due-diligence skill (exit, supply ownership, liquidity safety,
privilege inventory) and the Solana annex (mint/freeze authority,
Token-2022 extensions, LP depth bands). Every point cites a piece of
evidence collected in the run; anything not probed scores 0 and is
marked unknown, never assumed safe.

Bands (same as the skill): 85-100 GO, 55-84 CAUTION, below 55 BLOCK.
Hard caps bind: the lowest applicable cap wins, caps never add up.
"""

# Liquidity depth bands in USD (portable band from the Solana annex).
DEEP_LIQUIDITY_USD = 250_000
FAIR_LIQUIDITY_USD = 10_000
MIN_LIQUIDITY_USD = 1_000

# Wrapped SOL is the 1:1 SPL wrapper of native SOL. CoinGecko lists
# native SOL under id "solana" with no platforms.solana entry (a
# native coin is not a token contract on its own chain), so the agent
# maps it to the WSOL mint for onchain and RPC checks.
NATIVE_SOL_MINT = "So11111111111111111111111111111111111111112"

STABLECOIN_SYMBOLS = {
    "USDT", "USDC", "USDS", "DAI", "FDUSD", "TUSD", "USDD", "PYUSD", "USDG",
}


def score_authorities(mint_info):
    """30 points: mint authority (15) + freeze authority (15).

    A live freeze authority is the Solana honeypot: the authority can
    freeze any holder's token account, which blocks selling wallet by
    wallet. The skill caps that at 40 for any buy recommendation.
    """
    points = 0
    notes = []
    if mint_info is None:
        return 0, ["mint info unavailable, authorities unknown"], False, False
    mint_auth = mint_info.get("mint_authority")
    freeze_auth = mint_info.get("freeze_authority")
    if mint_auth is None:
        points += 15
        notes.append("mint authority renounced (null): supply cannot grow")
    else:
        notes.append("mint authority LIVE at %s: supply can still grow" % mint_auth)
    if freeze_auth is None:
        points += 15
        notes.append("freeze authority renounced (null): holders cannot be frozen")
    else:
        notes.append(
            "freeze authority LIVE at %s: any holder can be frozen" % freeze_auth
        )
    return points, notes, mint_auth is not None, freeze_auth is not None


def score_liquidity(total_reserve_usd, has_market_data, venues=None):
    """25 points: observable exit depth.

    total_reserve_in_usd comes from the keyless onchain token endpoint
    (aggregate reserve across pools). When it is missing but the coin
    has CoinGecko market data, exit may exist through centralised
    venues, so partial credit is given and the gap is stated. The
    venues summary (from /coins/{id}/tickers) lifts that partial
    credit from 10 to 15 when the token trades on at least 3 venues
    with a median bid-ask spread at or below 1%: a real, tight
    market, not just a listing.
    """
    venues = venues or {}
    count = venues.get("count") or 0
    spread = venues.get("median_spread_pct")
    if total_reserve_usd is None:
        if has_market_data:
            if count >= 3 and spread is not None and spread <= 1.0:
                return 15, [
                    "no onchain reserve data, but %d tickers on page 1 "
                    "with median spread %.2f%%" % (count, spread)
                ]
            if count:
                return 10, [
                    "no onchain reserve data, exit only via listed "
                    "venues (%d tickers on page 1)" % count
                ]
            return 10, ["no onchain reserve data, exit only via listed venues"]
        return 0, ["no onchain reserve and no market data: no observable exit"]
    if total_reserve_usd >= DEEP_LIQUIDITY_USD:
        notes = ["deep reserve: $%s" % _usd(total_reserve_usd)]
    elif total_reserve_usd >= FAIR_LIQUIDITY_USD:
        notes = ["fair reserve: $%s" % _usd(total_reserve_usd)]
    elif total_reserve_usd >= MIN_LIQUIDITY_USD:
        notes = ["thin reserve: $%s" % _usd(total_reserve_usd)]
    else:
        return 0, ["reserve below $1,000: $%s" % _usd(total_reserve_usd)]
    if count:
        notes.append("also listed on %d venues (tickers, page 1)" % count)
    if total_reserve_usd >= DEEP_LIQUIDITY_USD:
        return 25, notes
    if total_reserve_usd >= FAIR_LIQUIDITY_USD:
        return 18, notes
    return 8, notes


def score_holders(top10_share_pct):
    """15 points: top 10 holder concentration (pool vaults not stripped).

    The share is computed from Solana RPC getTokenLargestAccounts
    against total supply, or from the CoinGecko /top_holders
    percentages when the RPC call fails (key-gated endpoint, needs
    COINGECKO_API_KEY). Pool vaults are NOT stripped in either case
    (rank 1 is usually an LP pool), so the share is an upper bound
    and the memo says so.
    """
    if top10_share_pct is None:
        return 0, ["top 10 holder share unknown"]
    if top10_share_pct <= 20:
        return 15, ["top 10 hold %.1f%% of supply" % top10_share_pct]
    if top10_share_pct <= 40:
        return 10, ["top 10 hold %.1f%% of supply" % top10_share_pct]
    if top10_share_pct <= 60:
        return 5, ["top 10 hold %.1f%% of supply" % top10_share_pct]
    return 0, ["top 10 hold %.1f%% of supply: concentrated" % top10_share_pct]


def score_market_activity(volume_24h_usd, chart_ok, has_fdv):
    """15 points: volume (8) + price history (4) + FDV present (3)."""
    points = 0
    notes = []
    if volume_24h_usd is None:
        notes.append("24h volume unknown")
    elif volume_24h_usd >= 1_000_000:
        points += 8
        notes.append("24h volume $%s" % _usd(volume_24h_usd))
    elif volume_24h_usd >= 100_000:
        points += 5
        notes.append("24h volume $%s" % _usd(volume_24h_usd))
    elif volume_24h_usd >= 10_000:
        points += 2
        notes.append("24h volume $%s" % _usd(volume_24h_usd))
    else:
        notes.append("24h volume low: $%s" % _usd(volume_24h_usd))
    if chart_ok:
        points += 4
        notes.append("30 day price history available")
    else:
        notes.append("30 day price history unavailable")
    if has_fdv:
        points += 3
        notes.append("FDV reported")
    else:
        notes.append("FDV not reported")
    return points, notes


def score_transparency(has_coin_id, has_links, has_categories):
    """15 points: CoinGecko listing (8) + links (4) + categories (3)."""
    points = 0
    notes = []
    if has_coin_id:
        points += 8
        notes.append("listed on CoinGecko with a coin id")
    else:
        notes.append("no CoinGecko coin id: onchain data only")
    if has_links:
        points += 4
        notes.append("homepage or community links listed")
    else:
        notes.append("no homepage or community links listed")
    if has_categories:
        points += 3
        notes.append("categories listed")
    else:
        notes.append("no categories listed")
    return points, notes


def apply_caps(raw_score, flags):
    """Return (capped_score, [cap notes]). Lowest applicable cap wins."""
    caps = []
    if flags.get("freeze_live"):
        caps.append((40, "live freeze authority caps score at 40"))
    if flags.get("no_exit"):
        caps.append((40, "no observable exit caps score at 40"))
    if flags.get("thin_liquidity"):
        caps.append((55, "thin unlocked liquidity caps score at 55"))
    if flags.get("live_mint_and_concentrated"):
        caps.append((60, "live mint authority plus concentrated holders caps at 60"))
    if flags.get("holders_unknown"):
        caps.append((84, "unknown holder concentration caps score at 84"))
    growth = flags.get("supply_grew_live_mint")
    if isinstance(growth, (int, float)):
        caps.append((
            55,
            "total supply grew %.1f%% in 30 days with live mint "
            "authority caps score at 55" % growth,
        ))
    if not caps:
        return raw_score, []
    # Only a cap below the raw score actually binds; a higher cap is
    # not the reason for the verdict and is left out of the notes.
    binding = [(v, n) for v, n in caps if v < raw_score]
    if not binding:
        return raw_score, []
    cap_value, cap_note = min(binding, key=lambda c: c[0])
    return cap_value, [cap_note]


def verdict_for(score):
    """Map a 0-100 score to GO, CAUTION, or BLOCK."""
    if score >= 85:
        return "GO"
    if score >= 55:
        return "CAUTION"
    return "BLOCK"


def _usd(value):
    return "{:,.0f}".format(float(value))
