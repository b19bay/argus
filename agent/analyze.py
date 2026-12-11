"""Gather-then-score pipeline for one token.

Input is either a Solana mint address (base58, 32-44 chars) or a
ticker / name / CoinGecko id. Every number in the report carries its
source endpoint and fetch time (UTC). Anything not obtained is
recorded in report["unavailable"] with the reason, never invented.

Call budget per memo (keyless, 15 s pacing, max 4 calls per minute):
  address path: up to 13 CoinGecko calls + 2 Solana RPC calls
  ticker path:  up to 14 CoinGecko calls + 2 Solana RPC calls
With COINGECKO_API_KEY set the three key-only supply calls are added
(total/circulating supply charts, supply breakdown), about 16-17
calls at 1 s pacing. The gated onchain probes (/info, /top_holders,
/pools) are attempted on every run unless --no-gated-probe is
passed: live tests show they return HTTP 401 without a key, and the
memo records that evidence. With COINGECKO_API_KEY set they return
real data instead. The key-only supply endpoints are NOT attempted
keyless: they were verified 401 on 8 Dec 2026 (see
API-MAXIMIZATION.md), so re-probing them on every keyless run would
burn the shared per-minute budget for a known answer. They are
attempted only when a key is present.
"""

from datetime import datetime, timezone

from . import scoring

BASE58_ALPHABET = set(
    "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
)
SOLANA_NETWORK = "solana"
COMPARABLES_CATEGORY = "solana-ecosystem"


def utcnow_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def is_solana_address(text):
    return (
        32 <= len(text) <= 44
        and all(ch in BASE58_ALPHABET for ch in text)
    )


def _num(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


class Report:
    """Collects facts, sources, gaps, and the final score."""

    def __init__(self, raw_input):
        self.raw_input = raw_input
        self.input_kind = "address" if is_solana_address(raw_input) else "ticker"
        self.started_at = utcnow_iso()
        self.name = None
        self.symbol = None
        self.mint_address = raw_input if self.input_kind == "address" else None
        self.mint_note = None
        self.coin_id = None
        self.categories = []
        self.market = {}
        self.links = {"homepage": None, "twitter": None, "has_links": False}
        self.chart = {}
        self.onchain = {}
        self.onchain_status = None
        self.rpc_mint = None
        self.rpc_mint_error = None
        self.supply_note = None
        self.holders = {}
        self.holders_error = None
        self.comparables = []
        self.comparables_filter = None
        self.tickers = {}
        self.ohlc = {}
        self.supply_trend = {}
        self.supply_breakdown = {}
        self.market_context = {}
        self.context_category_id = None
        self.has_supply_breakdown = False
        self.top_traders = []
        self.pool_events = {}
        self.gated = {}
        self.unavailable = []
        self.sources = []
        self.score = None

    def note_source(self, endpoint, status):
        self.sources.append(
            {"endpoint": endpoint, "status": status, "fetched_at_utc": utcnow_iso()}
        )

    def missing(self, item, reason):
        self.unavailable.append({"item": item, "reason": reason})


def resolve_ticker(client, report, query):
    """Resolve a ticker/name to CoinGecko coin data via /search first.

    Search-first is deliberate: a bare id can be a different, smaller
    project than the one the user means (live example: /coins/jupiter
    is "Jupiter Project", a $137K token, while the Jupiter Exchange
    token ranks far higher in /search for the same query). /search
    results are sorted by market cap, so the best symbol match by rank
    is the intended coin. Docs recommend the same: always resolve IDs
    first with /search.
    """
    status, found = client.get("/search", params={"query": query.strip()})
    report.note_source("GET /search?query=%s" % query.strip(), status)
    if status != 200 or not found or not found.get("coins"):
        report.missing("ticker resolution", "no /search match for %r" % query)
        return None
    coins = found["coins"]
    query_up = query.strip().upper()

    def rank(coin):
        market_cap_rank = coin.get("market_cap_rank")
        return market_cap_rank if isinstance(market_cap_rank, int) else 10 ** 9

    symbol_matches = [
        c for c in coins if c.get("symbol", "").upper() == query_up
    ]
    if symbol_matches:
        # Ticker query: the biggest coin with that symbol wins.
        pick = min(symbol_matches, key=rank)
    else:
        # Name query: /search results are sorted by market cap, so the
        # first result is the best-known match. Do NOT prefer an exact
        # id match here: a small project can own the bare id (live
        # example: id "jupiter" is Jupiter Project, rank 4884, while
        # the Jupiter Exchange token is the first search result).
        pick = coins[0]
    coin_id = pick["id"]
    status, coin = client.get("/coins/%s" % coin_id)
    report.note_source("GET /coins/%s" % coin_id, status)
    if status == 200 and coin:
        return coin
    report.missing("coin data", "/coins/%s returned HTTP %s" % (coin_id, status))
    return None


def resolve_address_via_list(client, report, mint_address):
    """Fallback: find a CoinGecko id for a mint via /coins/list.

    The keyless onchain token endpoint (the direct address lookup)
    returns HTTP 401 intermittently without a key. /coins/list with
    include_platform=true is one call that returns every coin with its
    platform addresses, so the mint can be matched locally. The list
    is large; it is fetched once and cached for the run.
    """
    status, coins = client.get(
        "/coins/list", params={"include_platform": "true"}
    )
    report.note_source("GET /coins/list?include_platform=true", status)
    if status != 200 or not coins:
        report.missing(
            "address to coin id lookup",
            "GET /coins/list returned HTTP %s" % status,
        )
        return None
    for coin in coins:
        platforms = coin.get("platforms") or {}
        if platforms.get("solana") == mint_address:
            return coin.get("id")
    report.missing(
        "address to coin id lookup",
        "mint %s not found in /coins/list platforms" % mint_address,
    )
    return None


def fetch_onchain_ohlcv(client, report, mint_address):
    """DEX price history for UNLISTED tokens. KEY-ONLY.

    GET /onchain/networks/solana/tokens/{address}/ohlcv/day returns
    per-token OHLCV aggregated across pools. Listed tokens already
    have /coins market_chart + ohlc, so this runs only when the token
    has no CoinGecko coin id: for an unlisted token it is the only
    price history available. Returns HTTP 401 keyless (onchain
    family), so keyless runs skip the attempt.
    """
    if client.api_key is None:
        return {}
    if report.coin_id:
        return {}
    path = "/onchain/networks/%s/tokens/%s/ohlcv/day" % (
        SOLANA_NETWORK, mint_address
    )
    status, data = client.get(
        path, params={"aggregate": "1", "limit": "30"}
    )
    report.note_source("GET %s?aggregate=1&limit=30" % path, status)
    ohlcv = (data or {}).get("data") or {}
    rows = ohlcv.get("ohlcv_list") or []
    if status != 200 or len(rows) < 2:
        report.missing(
            "DEX price history (unlisted token)",
            "GET %s returned HTTP %s" % (path, status),
        )
        return {}
    closes = []
    for row in rows:
        try:
            closes.append(float(row[4]))
        except (TypeError, ValueError, IndexError):
            continue
    if len(closes) < 2:
        report.missing("DEX price history (unlisted token)", "no usable closes")
        return {}
    first, last = closes[0], closes[-1]
    report.chart = {
        "points": len(closes),
        "start_price_usd": first,
        "end_price_usd": last,
        "change_30d_pct": (last / first - 1) * 100 if first else None,
        "change_7d_pct": None,
        "high_30d_usd": max(closes),
        "low_30d_usd": min(closes),
        "high_7d_usd": None,
        "low_7d_usd": None,
        "source": "CoinGecko onchain token OHLCV (daily)",
    }
    return report.chart


def fetch_onchain_top_traders(client, report, mint_address):
    """Top traders by realized PnL. KEY-ONLY.

    GET /onchain/networks/solana/tokens/{address}/top_traders returns
    the biggest traders with realized PnL, buy/sell counts and
    average buy/sell prices. Beta endpoint, tokens created after
    1 Sep 2023 only, no stablecoins or wrapped natives. Returns
    HTTP 401 keyless (onchain family), so keyless runs skip it.
    """
    if client.api_key is None:
        return {}
    path = "/onchain/networks/%s/tokens/%s/top_traders" % (
        SOLANA_NETWORK, mint_address
    )
    status, data = client.get(path, params={"traders": "10"})
    report.note_source("GET %s?traders=10" % path, status)
    traders = ((data or {}).get("data") or {}).get("attributes", {}).get(
        "traders"
    ) or []
    if status != 200 or not traders:
        report.missing(
            "top traders",
            "GET %s returned HTTP %s" % (path, status),
        )
        return {}
    parsed = []
    for trader in traders[:5]:
        parsed.append({
            "address": trader.get("address"),
            "realized_pnl_usd": _num(trader.get("realized_pnl_usd")),
            "total_buy_usd": _num(trader.get("total_buy_usd")),
            "total_sell_usd": _num(trader.get("total_sell_usd")),
            "total_buy_count": trader.get("total_buy_count"),
            "total_sell_count": trader.get("total_sell_count"),
            "avg_buy_price_usd": _num(trader.get("average_buy_price_usd")),
            "avg_sell_price_usd": _num(trader.get("average_sell_price_usd")),
        })
    report.top_traders = parsed
    return parsed


def fetch_onchain_pool_events(client, report):
    """Liquidity add/remove events on the token's top pool. KEY-ONLY.

    Uses the top pool address from the gated /tokens/{address}/pools
    probe, then GET /onchain/networks/solana/pools/{pool}/
    liquidity_events. A recent large `remove` is the onchain rug
    signal: liquidity pulled out of the pool. Supported on Solana
    only for PumpSwap and Meteora DAMM v2 pools. Returns HTTP 401
    keyless (onchain family), so keyless runs skip it.
    """
    if client.api_key is None:
        return {}
    gated_pools = (report.gated or {}).get("top_pools") or {}
    pools = (gated_pools.get("data") or {}).get("data") or []
    if not pools:
        return {}
    pool = pools[0]
    pool_address = (pool.get("attributes") or {}).get("address")
    if not pool_address:
        return {}
    path = "/onchain/networks/%s/pools/%s/liquidity_events" % (
        SOLANA_NETWORK, pool_address
    )
    status, data = client.get(path, params={"per_page": "20"})
    report.note_source("GET %s?per_page=20" % path, status)
    events = (data or {}).get("data") or []
    if status != 200:
        report.missing(
            "pool liquidity events",
            "GET %s returned HTTP %s" % (path, status),
        )
        return {}
    removes = 0
    adds = 0
    removed_usd = 0.0
    added_usd = 0.0
    last_remove = None
    for event in events:
        attrs = event.get("attributes") or {}
        kind = attrs.get("kind")
        volume = _num(attrs.get("volume_in_usd")) or 0.0
        if kind == "remove":
            removes += 1
            removed_usd += volume
            last_remove = attrs.get("block_timestamp") or last_remove
        elif kind == "add":
            adds += 1
            added_usd += volume
    report.pool_events = {
        "pool_address": pool_address,
        "events_seen": len(events),
        "adds": adds,
        "removes": removes,
        "added_usd": added_usd,
        "removed_usd": removed_usd,
        "last_remove_ts": last_remove,
    }
    return report.pool_events


def fetch_new_pools(client, limit=10):
    """Newest Solana pools: GET /onchain/networks/solana/new_pools.

    Scout mode (--scout-new). Returns the newest pools with price,
    FDV, market cap, 24h change, reserve, 24h volume and buy/sell
    counts. Verified 200 keyless on 8 Dec 2026 (probe): this onchain
    endpoint is open without a key, unlike the rest of the onchain
    family. Note: the pool attributes carry no community
    suspicious-report field (verified 9 Dec 2026, see
    API-FIDELITY.md), so none is shown; the earlier build printed
    "None" for a field that does not exist.
    """
    path = "/onchain/networks/%s/new_pools" % SOLANA_NETWORK
    status, data = client.get(path)
    if status != 200 or not data:
        return {"status": status, "pools": []}
    pools = []
    for item in (data.get("data") or [])[:limit]:
        attrs = item.get("attributes") or {}
        tx = (attrs.get("transactions") or {}).get("h24") or {}
        vol = (attrs.get("volume_usd") or {}).get("h24")
        change = (attrs.get("price_change_percentage") or {}).get("h24")
        # The response carries no "included" array: the base token
        # address is the relationship id minus the "solana_" prefix,
        # and its symbol is the first half of the pool name
        # ("BOCCA / JUP"). No name lookup is possible in this call.
        rel = (item.get("relationships") or {}).get("base_token") or {}
        base_id = (rel.get("data") or {}).get("id") or ""
        base_address = base_id[len("solana_"):] if base_id.startswith("solana_") else base_id
        pool_name = attrs.get("name") or ""
        base_symbol = pool_name.split(" / ")[0] if " / " in pool_name else None
        # DEX id comes from relationships.dex when the API returns
        # it; shown only when present, never assumed.
        dex_rel = (item.get("relationships") or {}).get("dex") or {}
        dex_id = (dex_rel.get("data") or {}).get("id")
        pools.append({
            "name": pool_name,
            "pool_address": attrs.get("address"),
            "pool_created_at": attrs.get("pool_created_at"),
            "dex": dex_id,
            "price_usd": _num(attrs.get("base_token_price_usd")),
            "fdv_usd": _num(attrs.get("fdv_usd")),
            "market_cap_usd": _num(attrs.get("market_cap_usd")),
            "change_24h_pct": _num(change),
            "reserve_usd": _num(attrs.get("reserve_in_usd")),
            "volume_h24_usd": _num(vol),
            "buys_h24": tx.get("buys"),
            "sells_h24": tx.get("sells"),
            "buyers_h24": tx.get("buyers"),
            "sellers_h24": tx.get("sellers"),
            "base_token_name": None,
            "base_token_symbol": base_symbol,
            "base_token_address": base_address or None,
            "coingecko_coin_id": None,
        })
    return {"status": status, "pools": pools}


def fetch_onchain_token(client, report, mint_address):
    """Keyless onchain token data: price, FDV, reserve, volume."""
    path = "/onchain/networks/%s/tokens/%s" % (SOLANA_NETWORK, mint_address)
    status, data = client.get(path)
    report.note_source("GET " + path, status)
    report.onchain_status = status
    if status != 200 or not data:
        report.missing(
            "onchain token data",
            "GET %s returned HTTP %s" % (path, status),
        )
        return None
    attrs = (data.get("data") or {}).get("attributes") or {}
    report.onchain = {
        "name": attrs.get("name"),
        "symbol": attrs.get("symbol"),
        "decimals": attrs.get("decimals"),
        "price_usd": _num(attrs.get("price_usd")),
        "fdv_usd": _num(attrs.get("fdv_usd")),
        "market_cap_usd": _num(attrs.get("market_cap_usd")),
        "total_reserve_usd": _num(attrs.get("total_reserve_in_usd")),
        "volume_24h_usd": _num((attrs.get("volume_usd") or {}).get("h24")),
        "total_supply": _num(attrs.get("normalized_total_supply")),
        "coingecko_coin_id": attrs.get("coingecko_coin_id"),
    }
    return report.onchain


def probe_gated_onchain(client, report, mint_address):
    """Attempt the key-gated onchain endpoints and record the outcome.

    Live keyless tests return HTTP 401 for all three. The attempt is
    kept because the endpoints are part of the memo spec, and an
    Analyst Pro key (COINGECKO_API_KEY) turns them into real data. A 401 is
    recorded as unavailable with its status, never retried as if it
    were a rate limit.
    """
    gated = {}
    for label, path in (
        ("token_info", "/onchain/networks/%s/tokens/%s/info"),
        ("top_holders", "/onchain/networks/%s/tokens/%s/top_holders"),
        ("top_pools", "/onchain/networks/%s/tokens/%s/pools"),
    ):
        full = path % (SOLANA_NETWORK, mint_address)
        status, data = client.get(full)
        report.note_source("GET " + full, status)
        gated[label] = {"status": status, "data": data}
        if status != 200:
            report.missing(
                "CoinGecko %s" % label.replace("_", " "),
                "GET %s returned HTTP %s: not available via public API "
                "without a key" % (full, status),
            )
    report.gated = gated
    return gated


def _apply_coin_data(report, coin):
    """Parse one coin dict (from /coins/{id} or the contract lookup)
    into the report: market data, categories, links, platforms."""
    market = (coin.get("market_data") or {})
    usd = lambda key: _num((market.get(key) or {}).get("usd"))
    # Note: in /coins/{id} the *_in_currency change fields are dicts
    # keyed by currency ({"usd": -4.02}), unlike /coins/markets where
    # they are flat numbers. Extract the usd leg here.
    usd_pct = lambda key: _num((market.get(key) or {}).get("usd"))
    report.market = {
        "price_usd": usd("current_price"),
        "market_cap_usd": usd("market_cap"),
        "fdv_usd": usd("fully_diluted_valuation"),
        "volume_24h_usd": usd("total_volume"),
        "price_change_24h_pct": usd_pct("price_change_percentage_24h_in_currency"),
        "price_change_7d_pct": usd_pct("price_change_percentage_7d_in_currency"),
        "price_change_30d_pct": usd_pct(
            "price_change_percentage_30d_in_currency"
        ),
        "ath_usd": usd("ath"),
        "ath_change_pct": usd_pct("ath_change_percentage"),
        "ath_date": (market.get("ath_date") or {}).get("usd"),
        "atl_usd": (market.get("atl") or {}).get("usd"),
        "atl_change_pct": usd_pct("atl_change_percentage"),
        "atl_date": (market.get("atl_date") or {}).get("usd"),
        "change_1h_pct": usd_pct("price_change_percentage_1h_in_currency"),
        "high_24h_usd": usd("high_24h"),
        "low_24h_usd": usd("low_24h"),
        "market_cap_rank": market.get("market_cap_rank"),
        "sentiment_up_pct": coin.get("sentiment_votes_up_percentage"),
        "sentiment_down_pct": coin.get("sentiment_votes_down_percentage"),
        "circulating_supply": market.get("circulating_supply"),
        "total_supply": market.get("total_supply"),
        "max_supply": market.get("max_supply"),
        "last_updated": market.get("last_updated"),
    }
    report.categories = coin.get("categories") or []
    report.has_supply_breakdown = bool(coin.get("has_supply_breakdown"))
    links = coin.get("links") or {}
    homepages = [u for u in (links.get("homepage") or []) if u]
    repos = (links.get("repos_url") or {}).get("github") or []
    github = next((u for u in repos if u), None)
    blockchain = [u for u in (links.get("blockchain_site") or []) if u]
    # "Community links" for the transparency score is every public
    # link channel the coin lists, not only homepage + twitter:
    # telegram, subreddit, GitHub, block explorer, whitepaper. All
    # come from the same /coins/{id} response, no extra call.
    # Fidelity change, 9 Dec 2026, see API-FIDELITY.md.
    report.links = {
        "homepage": homepages[0] if homepages else None,
        "twitter": (links.get("twitter_screen_name") or None),
        "telegram": links.get("telegram_channel_identifier") or None,
        "subreddit": links.get("subreddit_url") or None,
        "github": github,
        "blockchain_site": blockchain[0] if blockchain else None,
        "whitepaper": links.get("whitepaper") or None,
        "has_links": bool(
            homepages or links.get("twitter_screen_name")
            or links.get("telegram_channel_identifier")
            or links.get("subreddit_url") or github or blockchain
            or links.get("whitepaper")
        ),
    }
    platforms = coin.get("platforms") or {}
    if platforms.get("solana"):
        report.mint_address = platforms["solana"]
    elif coin.get("id") == "solana":
        # Native SOL has no token contract; its 1:1 SPL wrapper is WSOL.
        report.mint_address = scoring.NATIVE_SOL_MINT
        report.mint_note = (
            "Native SOL has no mint of its own, so onchain and RPC "
            "checks use Wrapped SOL (WSOL), its 1:1 SPL wrapper."
        )
    return coin


def fetch_coin(client, report, coin_id):
    """Full coin data: market data, categories, links, platforms."""
    path = "/coins/%s" % coin_id
    status, coin = client.get(path)
    report.note_source("GET " + path, status)
    if status != 200 or not coin:
        report.missing("coin data", "GET %s returned HTTP %s" % (path, status))
        return None
    return _apply_coin_data(report, coin)


def fetch_contract_coin(client, report, mint_address):
    """Direct coin lookup by Solana mint: GET /coins/solana/contract/{mint}.

    Verified 200 keyless on 8 Dec 2026 (probe). One small call
    returns the full coin dict (id, market data, categories, links,
    platforms) plus the embedded tickers, so for an address input it
    replaces both the onchain-token call and the /coins/list fallback
    as the way to find the coin id. The embedded tickers are parsed
    into report.tickers, so fetch_tickers can skip its own call.
    """
    path = "/coins/solana/contract/%s" % mint_address
    status, coin = client.get(path)
    report.note_source("GET " + path, status)
    if status != 200 or not coin:
        report.missing(
            "contract lookup",
            "GET %s returned HTTP %s" % (path, status),
        )
        return None
    _apply_coin_data(report, coin)
    embedded = coin.get("tickers") or []
    if embedded:
        report.tickers = parse_tickers(embedded, source="contract lookup")
    return coin


def fetch_chart(client, report, coin_id):
    """30 day market chart; 7 and 30 day changes computed from it."""
    path = "/coins/%s/market_chart" % coin_id
    status, chart = client.get(
        path, params={"vs_currency": "usd", "days": "30"}
    )
    report.note_source("GET %s?vs_currency=usd&days=30" % path, status)
    if status != 200 or not chart:
        report.missing(
            "30 day price history",
            "GET %s returned HTTP %s" % (path, status),
        )
        return None
    prices = chart.get("prices") or []
    if len(prices) < 2:
        report.missing("30 day price history", "chart returned no usable points")
        return None
    first_ts, first_px = prices[0]
    last_ts, last_px = prices[-1]
    seven_days_ago = last_ts - 7 * 24 * 3600 * 1000
    week_px = first_px
    for ts, px in prices:
        if ts <= seven_days_ago:
            week_px = px
        else:
            break
    day_prices = [px for _, px in prices]
    week_prices = [px for ts, px in prices if ts >= seven_days_ago]
    report.chart = {
        "points": len(prices),
        "start_price_usd": first_px,
        "end_price_usd": last_px,
        "change_30d_pct": (last_px / first_px - 1) * 100 if first_px else None,
        "change_7d_pct": (last_px / week_px - 1) * 100 if week_px else None,
        "high_30d_usd": max(day_prices),
        "low_30d_usd": min(day_prices),
        "high_7d_usd": max(week_prices) if week_prices else None,
        "low_7d_usd": min(week_prices) if week_prices else None,
    }
    return report.chart


def parse_tickers(tickers, source):
    """Summarize a tickers list into venue data.

    The list can come from GET /coins/{id}/tickers (with depth=true)
    or embedded in a contract lookup. Fields used: market name,
    converted_volume usd, trust_score, bid_ask_spread_percentage,
    is_stale, is_anomaly, cost_to_move_up/down_usd (depth only).
    """
    venues = []
    spreads = []
    trusted = 0
    stale = 0
    anomaly = 0
    for tick in tickers or []:
        market = (tick.get("market") or {}).get("name") or "unknown"
        vol = _num((tick.get("converted_volume") or {}).get("usd"))
        if vol is None:
            vol = _num(tick.get("volume"))
        spread = _num(tick.get("bid_ask_spread_percentage"))
        if spread is not None:
            spreads.append(spread)
        trust = tick.get("trust_score")
        if trust == "green":
            trusted += 1
        if tick.get("is_stale"):
            stale += 1
        if tick.get("is_anomaly"):
            anomaly += 1
        venues.append({
            "market": market,
            "base": tick.get("base"),
            "target": tick.get("target"),
            "volume_usd": vol,
            "trust_score": trust,
            "spread_pct": spread,
            "is_stale": bool(tick.get("is_stale")),
            "is_anomaly": bool(tick.get("is_anomaly")),
            "cost_to_move_up_usd": _num(tick.get("cost_to_move_up_usd")),
            "cost_to_move_down_usd": _num(tick.get("cost_to_move_down_usd")),
        })
    venues.sort(key=lambda v: (v["volume_usd"] or 0), reverse=True)
    spreads.sort()
    median_spread = None
    if spreads:
        mid = len(spreads) // 2
        if len(spreads) % 2:
            median_spread = spreads[mid]
        else:
            median_spread = (spreads[mid - 1] + spreads[mid]) / 2
    return {
        "source": source,
        "count": len(venues),
        "trusted_green": trusted,
        "stale": stale,
        "anomaly": anomaly,
        "median_spread_pct": median_spread,
        "top": venues[:5],
    }


def fetch_tickers(client, report, coin_id):
    """Trading venues: GET /coins/{id}/tickers?order=volume_desc&depth=true.

    Verified 200 keyless on 8 Dec 2026 (probe). Skipped when the
    contract lookup already supplied embedded tickers.
    """
    if report.tickers:
        return report.tickers
    path = "/coins/%s/tickers" % coin_id
    status, data = client.get(
        path, params={"order": "volume_desc", "depth": "true"}
    )
    report.note_source("GET %s?order=volume_desc&depth=true" % path, status)
    if status != 200 or not data or not data.get("tickers"):
        report.missing(
            "trading venues",
            "GET %s returned HTTP %s" % (path, status),
        )
        return {}
    report.tickers = parse_tickers(data["tickers"], source="/coins/{id}/tickers")
    return report.tickers


def fetch_ohlc(client, report, coin_id):
    """7 day OHLC candles: GET /coins/{id}/ohlc?vs_currency=usd&days=7.

    Verified 200 keyless on 8 Dec 2026 (probe, 42 candles at 4h
    granularity). Candles are grouped into UTC calendar days BEFORE
    any move or range is computed: the "biggest single-day move" and
    "widest daily range" are true per-day numbers. A 4h candle move
    is not a daily move, and the earlier build reported it as one
    (fidelity fix, 9 Dec 2026, see API-FIDELITY.md). Feeds the
    volatility and why-did-it-move sections, not the score.
    """
    path = "/coins/%s/ohlc" % coin_id
    status, candles = client.get(
        path, params={"vs_currency": "usd", "days": "7"}
    )
    report.note_source("GET %s?vs_currency=usd&days=7" % path, status)
    if status != 200 or not candles or len(candles) < 2:
        report.missing(
            "7 day OHLC candles",
            "GET %s returned HTTP %s" % (path, status),
        )
        return {}
    # Group 4h candles into UTC calendar days. A day's open is its
    # first candle's open, its close the last candle's close, its
    # high/low the extremes across its candles.
    days = {}
    day_order = []
    timestamps = []
    for candle in candles:
        try:
            ts, open_px, high_px, low_px, close_px = candle
        except (TypeError, ValueError):
            continue
        if not open_px or not close_px:
            continue
        timestamps.append(ts)
        day = datetime.fromtimestamp(
            ts / 1000, tz=timezone.utc
        ).date().isoformat()
        if day not in days:
            days[day] = {
                "open": open_px, "high": high_px,
                "low": low_px, "close": close_px,
            }
            day_order.append(day)
        else:
            entry = days[day]
            entry["high"] = max(entry["high"], high_px)
            entry["low"] = min(entry["low"], low_px)
            entry["close"] = close_px
    if len(day_order) < 2:
        report.missing("7 day OHLC candles", "no usable candles returned")
        return {}
    moves = []
    ranges = []
    highs = []
    lows = []
    for day in day_order:
        entry = days[day]
        moves.append((entry["close"] / entry["open"] - 1) * 100)
        ranges.append(
            (entry["high"] - entry["low"]) / entry["close"] * 100
            if entry["close"] else 0
        )
        highs.append(entry["high"])
        lows.append(entry["low"])
    high_7d = max(highs)
    low_7d = min(lows)
    last_close = days[day_order[-1]]["close"]
    position = None
    if high_7d > low_7d:
        position = (last_close - low_7d) / (high_7d - low_7d) * 100
    granularity_hours = None
    if len(timestamps) >= 2:
        span_ms = max(timestamps) - min(timestamps)
        granularity_hours = round(
            span_ms / (len(timestamps) - 1) / 3600000, 1
        )
    report.ohlc = {
        "candles": len(timestamps),
        "days": len(day_order),
        "granularity_hours": granularity_hours,
        "max_daily_move_up_pct": max(moves),
        "max_daily_move_down_pct": min(moves),
        "max_daily_range_pct": max(ranges),
        "avg_daily_range_pct": sum(ranges) / len(ranges),
        "high_7d_usd": high_7d,
        "low_7d_usd": low_7d,
        "last_close_usd": last_close,
        "position_in_7d_range_pct": position,
    }
    return report.ohlc


def fetch_supply_charts(client, report, coin_id):
    """30 day total + circulating supply history. KEY-ONLY.

    Both endpoints return HTTP 401 keyless (verified 8 Dec 2026,
    probe), so keyless runs skip the attempt and record that instead
    of burning shared budget for a known answer. With
    COINGECKO_API_KEY set, the calls run and supply growth is
    computed: total supply growth with a live mint authority is
    evidence of ongoing minting and feeds a score cap.
    """
    if not client.api_key:
        report.missing(
            "supply trend (30 days)",
            "total_supply_chart and circulating_supply_chart return "
            "HTTP 401 keyless (verified 8 Dec 2026, see "
            "API-MAXIMIZATION.md); set COINGECKO_API_KEY to unlock",
        )
        return {}
    trend = {}
    for label, endpoint, key in (
        ("total", "total_supply_chart", "total_supply"),
        ("circulating", "circulating_supply_chart", "circulating_supply"),
    ):
        path = "/coins/%s/%s" % (coin_id, endpoint)
        params = {"days": "30", "interval": "daily"} if label == "total" else {"days": "30"}
        status, data = client.get(path, params=params)
        report.note_source("GET %s?days=30" % path, status)
        points = (data or {}).get(key) or []
        if status != 200 or len(points) < 2:
            report.missing(
                "supply trend (%s)" % label,
                "GET %s returned HTTP %s" % (path, status),
            )
            continue
        first = _num(points[0][1])
        last = _num(points[-1][1])
        change = None
        if first and last:
            change = (last / first - 1) * 100
        trend[label] = {
            "points": len(points),
            "start": first,
            "end": last,
            "change_30d_pct": change,
        }
    report.supply_trend = trend
    return trend


def fetch_supply_breakdown(client, report, coin_id):
    """Labeled non-circulating wallets. KEY-ONLY, and only when the
    coin reports has_supply_breakdown (field of /coins/{id}).

    Returns HTTP 401 keyless (verified 8 Dec 2026, probe), so keyless
    runs skip the attempt. With a key it returns supply_data plus
    non_circulating_wallets with address, label, balance and
    percentage of total supply: the labeled-wallet view of supply
    ownership (team, timelock, treasury).
    """
    if not client.api_key:
        report.missing(
            "supply breakdown",
            "supply_breakdown returns HTTP 401 keyless (verified "
            "8 Dec 2026, see API-MAXIMIZATION.md); set "
            "COINGECKO_API_KEY to unlock",
        )
        return {}
    if not report.has_supply_breakdown:
        report.missing(
            "supply breakdown",
            "coin reports has_supply_breakdown false in /coins/{id}",
        )
        return {}
    path = "/coins/%s/supply_breakdown" % coin_id
    status, data = client.get(path)
    report.note_source("GET " + path, status)
    if status != 200 or not data:
        report.missing(
            "supply breakdown",
            "GET %s returned HTTP %s" % (path, status),
        )
        return {}
    wallets = []
    for wallet in (data.get("non_circulating_wallets") or []):
        wallets.append({
            "address": wallet.get("address"),
            "label": wallet.get("label"),
            "balance": _num(wallet.get("balance")),
            "pct_of_total_supply": _num(
                wallet.get("percentage_of_total_supply")
            ),
            "anomaly": bool(wallet.get("anomaly")),
        })
    supply_data = data.get("supply_data") or {}
    report.supply_breakdown = {
        "total_supply": _num(supply_data.get("total_supply")),
        "circulating_supply": _num(supply_data.get("circulating_supply")),
        "non_circulating_supply": _num(
            supply_data.get("non_circulating_supply")
        ),
        "wallets": wallets,
    }
    return report.supply_breakdown


def fetch_market_context(client, report):
    """Four one-call context sources for the why-did-it-move section.

    Each is attempted and its outcome recorded; a failure only marks
    that piece of context unavailable. Sources: the token's
    categories, matched by name against /coins/categories, the whole
    market from /global, membership in /coins/top_gainers_losers
    (24h), and membership in /search/trending.
    """
    context = {}
    status, rows = client.get("/coins/categories")
    report.note_source("GET /coins/categories", status)
    if status == 200 and rows:
        # Coin categories in /coins/{id} are display NAMES ("Smart
        # Contract Platform"); the categories endpoint rows carry
        # both "id" (slug) and "name". Match on the name, not the
        # slug, or no category ever matches. Pick the token's first
        # real peer-group category (see the tag filter below); the
        # chosen category id is kept on the report so the megafilter
        # comparables call uses the same peer group (and a real id,
        # not a slugified name).
        by_name = {}
        for row in rows:
            by_name[(row.get("name") or "").lower()] = row
        coin_cats = report.categories or []
        wanted = set((name or "").lower() for name in coin_cats)
        # CoinGecko tags a coin with many cross-cutting labels:
        # chain ecosystems, launchpads, holdings, portfolios,
        # indexes. None of those is a peer group for price context
        # ("BNB Chain Ecosystem" is BONK's first category and
        # "CoinList Launchpad" is SOL's first match, and neither
        # says what drives the token's price). Skip them and take
        # the token's first remaining category in its own order;
        # fall back to any matching category if all are tags.
        tag_words = ("ecosystem", "launchpad", "holdings",
                     "portfolio", "index")
        chosen = None
        for name in coin_cats:
            low = (name or "").lower()
            if low in by_name and not any(
                    word in low for word in tag_words):
                chosen = by_name[low]
                break
        if chosen is None:
            for name in coin_cats:
                low = (name or "").lower()
                if low in by_name:
                    chosen = by_name[low]
                    break
        if chosen is not None:
            context["category"] = {
                "id": chosen.get("id"),
                "name": chosen.get("name"),
                "market_cap_change_24h_pct": _num(
                    chosen.get("market_cap_change_24h")
                ),
                "volume_24h_usd": _num(chosen.get("volume_24h")),
            }
            report.context_category_id = chosen.get("id")
        else:
            report.missing(
                "category context",
                "none of %s found in /coins/categories" % (wanted,),
            )
    else:
        report.missing(
            "category context",
            "GET /coins/categories returned HTTP %s" % status,
        )
    status, data = client.get("/global")
    report.note_source("GET /global", status)
    if status == 200 and data:
        glob = data.get("data") or {}
        fear = glob.get("fear_and_greed_index") or {}
        context["global"] = {
            "market_cap_change_24h_pct": _num(
                glob.get("market_cap_change_percentage_24h_usd")
            ),
            "btc_dominance_pct": _num(
                (glob.get("market_cap_percentage") or {}).get("btc")
            ),
            "fear_greed_value": fear.get("value"),
            "fear_greed_sentiment": fear.get("sentiment"),
        }
    else:
        report.missing(
            "global market context",
            "GET /global returned HTTP %s" % status,
        )
    status, data = client.get(
        "/coins/top_gainers_losers",
        params={"vs_currency": "usd", "duration": "24h"},
    )
    report.note_source("GET /coins/top_gainers_losers?duration=24h", status)
    if status == 200 and data:
        where = None
        change = None
        for side in ("top_gainers", "top_losers"):
            for row in data.get(side) or []:
                if row.get("id") == report.coin_id:
                    where = side
                    change = _num(row.get("usd_24h_change"))
        context["gainers_losers"] = {
            "available": True,
            "side": where,
            "change_24h_pct": change,
        }
    else:
        # No negative assertion here: when the call fails (HTTP 401
        # keyless) the memo must say "tidak tersedia", never "not in
        # the top 30", because absence of data is not evidence of
        # absence. Fidelity fix, 9 Dec 2026, see API-FIDELITY.md.
        context["gainers_losers"] = {"available": False}
        report.missing(
            "gainers/losers context",
            "GET /coins/top_gainers_losers returned HTTP %s" % status,
        )
    status, data = client.get("/search/trending")
    report.note_source("GET /search/trending", status)
    if status == 200 and data:
        ids = [c.get("item", {}).get("id") for c in (data.get("coins") or [])]
        context["trending"] = {
            "available": True,
            "is_trending": report.coin_id in ids,
            "rank": (ids.index(report.coin_id) + 1)
            if report.coin_id in ids else None,
        }
    else:
        # Same rule as above: a failed call is "tidak tersedia",
        # never "not trending".
        context["trending"] = {"available": False}
        report.missing(
            "trending context",
            "GET /search/trending returned HTTP %s" % status,
        )
    report.market_context = context
    return context


def fetch_comparables_markets(client, report, coin_id):
    """2-3 peers from the same category, one markets call.

    Fallback for fetch_comparables_megafilter: same peer shape, from
    the hardcoded solana-ecosystem category instead of the token's own
    category and market-cap band.
    """
    path = "/coins/markets"
    params = {
        "vs_currency": "usd",
        "category": COMPARABLES_CATEGORY,
        "per_page": "10",
        "page": "1",
        "price_change_percentage": "7d,30d",
    }
    status, rows = client.get(path, params=params)
    report.note_source("GET /coins/markets?category=solana-ecosystem", status)
    if status != 200 or not rows:
        report.missing(
            "comparables",
            "GET /coins/markets returned HTTP %s" % status,
        )
        return []
    peers = []
    for row in rows:
        if row.get("id") == coin_id:
            continue
        if (row.get("symbol") or "").upper() in scoring.STABLECOIN_SYMBOLS:
            continue
        peers.append(
            {
                "id": row.get("id"),
                "name": row.get("name"),
                "symbol": (row.get("symbol") or "").upper(),
                "price_usd": _num(row.get("current_price")),
                "market_cap_usd": _num(row.get("market_cap")),
                "fdv_usd": _num(row.get("fully_diluted_valuation")),
                "volume_24h_usd": _num(row.get("total_volume")),
                "change_7d_pct": row.get("price_change_percentage_7d_in_currency"),
                "change_30d_pct": row.get("price_change_percentage_30d_in_currency"),
            }
        )
        if len(peers) >= 3:
            break
    report.comparables = peers
    return peers


def fetch_comparables_megafilter(client, report, coin_id):
    """2-3 peers in the token's own category and market-cap band.

    GET /coins/megafilter filters by category plus a market-cap band
    of 0.2x-5x around the token, so peers are the same size, not just
    the biggest names in solana-ecosystem. Falls back to
    fetch_comparables_markets when megafilter fails or returns no
    usable peers. The filter used is recorded in
    report.comparables_filter for the memo.
    """
    mcap = report.market.get("market_cap_usd")
    # Use the category id resolved by fetch_market_context (the real
    # id from /coins/categories, same peer group as the why-did-it-
    # move section). Fall back to the slugified first category only
    # when the context call did not resolve one. Megafilter takes
    # the category SLUG, while /coins/{id} reports display names.
    raw_category = (report.categories or [None])[0] or COMPARABLES_CATEGORY
    category = getattr(report, "context_category_id", None) or "".join(
        ch if ch.isalnum() else "-" for ch in raw_category.lower()
    ).strip("-")
    while "--" in category:
        category = category.replace("--", "-")
    params = {
        "vs_currency": "usd",
        "category": category,
        "order": "market_cap_desc",
        "price_change_percentage": "7d,30d",
        "per_page": "20",
        "page": "1",
    }
    if mcap:
        params["market_cap_usd_min"] = str(mcap * 0.2)
        params["market_cap_usd_max"] = str(mcap * 5)
    status, rows = client.get("/coins/megafilter", params=params)
    report.note_source(
        "GET /coins/megafilter?category=%s" % category, status
    )
    if status != 200 or not rows:
        report.missing(
            "megafilter comparables",
            "GET /coins/megafilter returned HTTP %s, falling back to "
            "/coins/markets" % status,
        )
        return fetch_comparables_markets(client, report, coin_id)
    peers = []
    for row in rows:
        if row.get("id") == coin_id:
            continue
        if (row.get("symbol") or "").upper() in scoring.STABLECOIN_SYMBOLS:
            continue
        peers.append({
            "id": row.get("id"),
            "name": row.get("name"),
            "symbol": (row.get("symbol") or "").upper(),
            "price_usd": _num(row.get("current_price")),
            "market_cap_usd": _num(row.get("market_cap")),
            "fdv_usd": _num(row.get("fully_diluted_valuation")),
            "volume_24h_usd": _num(row.get("total_volume")),
            "change_7d_pct": row.get("price_change_percentage_7d_in_currency"),
            "change_30d_pct": row.get("price_change_percentage_30d_in_currency"),
        })
        if len(peers) >= 3:
            break
    if not peers:
        report.missing(
            "megafilter comparables",
            "megafilter returned no peers in band, falling back to "
            "/coins/markets",
        )
        return fetch_comparables_markets(client, report, coin_id)
    report.comparables = peers
    band = (
        "market cap 0.2x-5x of this token"
        if mcap else "no market-cap band (token market cap unknown)"
    )
    report.comparables_filter = (
        "CoinGecko /coins/megafilter, category %s, %s" % (category, band)
    )
    return peers


def _check_supply_mismatch(report):
    """Compare the RPC mint supply with the CoinGecko total supply.

    They should agree for one mint; a large gap is itself a finding
    (different mint, wrapped supply, or stale data) and is reported.
    Runs even when the largest-accounts call fails.
    """
    if not report.rpc_mint:
        return
    supply_raw = report.rpc_mint.get("supply_raw")
    decimals = report.rpc_mint.get("decimals")
    rpc_ui_supply = None
    if supply_raw not in (None, "") and decimals is not None:
        try:
            rpc_ui_supply = float(supply_raw) / (10 ** int(decimals))
        except (TypeError, ValueError):
            rpc_ui_supply = None
    cg_supply = report.market.get("total_supply") or report.onchain.get(
        "total_supply"
    )
    if rpc_ui_supply is not None and cg_supply:
        try:
            diff_pct = abs(rpc_ui_supply - float(cg_supply)) / float(cg_supply) * 100
        except (TypeError, ValueError, ZeroDivisionError):
            diff_pct = 0
        if diff_pct > 5:
            report.supply_note = (
                "Supply mismatch: Solana RPC reports %s tokens while "
                "CoinGecko reports total supply %s (%.0f%% apart). "
                "Treat supply figures with caution." % (
                    "{:,.0f}".format(rpc_ui_supply),
                    "{:,.0f}".format(float(cg_supply)),
                    diff_pct,
                )
            )


def _holders_from_gated_top_holders(report):
    """Fallback: holder share from CoinGecko /top_holders (key-gated).

    The gated probe (probe_gated_onchain) stores the response in
    report.gated["top_holders"]. The endpoint returns the top 10
    holders with a ready-made "percentage" per holder, so no total
    supply is needed to divide by. Used only when the Solana RPC
    largest-accounts call fails or returns nothing (the public RPC
    rate limits getTokenLargestAccounts from this VM). The
    percentages include LP vaults (rank 1 is usually an LP pool),
    so the share is still an upper bound, and the memo says so.
    Returns True when report.holders was set from the gated data.
    """
    gated = (report.gated or {}).get("top_holders") or {}
    if gated.get("status") != 200:
        return False
    data = (gated.get("data") or {}).get("data") or {}
    holders = (data.get("attributes") or {}).get("holders") or []
    top = []
    share = 0.0
    for entry in holders[:10]:
        pct = _num(entry.get("percentage"))
        amount = _num(entry.get("amount"))
        if pct is None:
            continue
        share += pct
        top.append({
            "address": entry.get("address"),
            "ui_amount": amount,
            "label": entry.get("label"),
        })
    if not top:
        return False
    total = report.onchain.get("total_supply") or report.market.get(
        "total_supply"
    )
    if report.onchain.get("total_supply"):
        total_source = "CoinGecko onchain normalized_total_supply"
    elif report.market.get("total_supply"):
        total_source = "CoinGecko /coins market_data total_supply"
    else:
        total_source = "not needed: CoinGecko reports percentages directly"
    note = (
        "Share from CoinGecko top_holders percentages. LP vaults "
        "are NOT stripped (rank 1 is usually an LP pool), so this "
        "share is an upper bound."
    )
    if report.holders_error:
        note += (
            " Solana RPC largest accounts failed in this run, so this "
            "endpoint was used instead."
        )
    report.holders = {
        "top10_share_pct": share,
        "top10": top,
        "total_supply": total,
        "total_supply_source": total_source,
        "source": "CoinGecko /onchain top_holders (key-gated endpoint)",
        "note": note,
    }
    return True


def fetch_solana_rpc(rpc, report):
    """Mint info + largest accounts from the Solana public RPC."""
    mint = report.mint_address
    if not mint:
        report.missing("Solana RPC checks", "no mint address known")
        return
    try:
        report.rpc_mint = rpc.get_mint_info(mint)
    except Exception as exc:  # noqa: BLE001 - reported, never fatal
        report.rpc_mint_error = str(exc)
        report.missing("Solana RPC mint info", str(exc))
    _check_supply_mismatch(report)
    try:
        accounts = rpc.get_largest_accounts(mint)
    except Exception as exc:  # noqa: BLE001 - reported, never fatal
        report.holders_error = str(exc)
        if _holders_from_gated_top_holders(report):
            return
        report.missing("Solana RPC largest accounts", str(exc))
        return
    if not accounts:
        if _holders_from_gated_top_holders(report):
            return
        report.missing("holder concentration", "largest accounts list empty")
        return
    decimals = None
    supply_raw = None
    if report.rpc_mint:
        decimals = report.rpc_mint.get("decimals")
        supply_raw = report.rpc_mint.get("supply_raw")
    total = None
    total_source = None
    if supply_raw not in (None, "") and decimals is not None:
        try:
            raw = float(supply_raw)
            if raw > 0:
                total = raw / (10 ** int(decimals))
                total_source = "Solana RPC getAccountInfo supply"
        except (TypeError, ValueError):
            total = None
    if total is None and report.onchain.get("total_supply"):
        total = report.onchain["total_supply"]
        total_source = "CoinGecko onchain normalized_total_supply"
    if total is None and report.market.get("total_supply"):
        total = report.market["total_supply"]
        total_source = "CoinGecko /coins market_data total_supply"
    if not total:
        if _holders_from_gated_top_holders(report):
            return
        report.missing(
            "holder concentration",
            "no usable total supply to divide largest accounts by",
        )
        return
    top = []
    top_sum = 0.0
    for entry in accounts[:10]:
        ui = _num(entry.get("uiAmountString"))
        if ui is None and entry.get("amount") is not None and decimals is not None:
            try:
                ui = float(entry["amount"]) / (10 ** int(decimals))
            except (TypeError, ValueError):
                ui = None
        if ui is None:
            continue
        top.append({"address": entry.get("address"), "ui_amount": ui})
        top_sum += ui
    share = (top_sum / total * 100) if total else None
    report.holders = {
        "top10_share_pct": share,
        "top10": top,
        "total_supply": total,
        "total_supply_source": total_source,
        "source": "Solana RPC getTokenLargestAccounts",
        "note": "Pool vaults are NOT stripped: the per-pool endpoint is "
        "key-gated, so this share is an upper bound.",
    }


def build_score(report):
    """Score the collected evidence and set report.score."""
    mint = report.rpc_mint
    auth_points, auth_notes, mint_live, freeze_live = scoring.score_authorities(mint)
    reserve = report.onchain.get("total_reserve_usd")
    has_market = bool(report.market.get("price_usd"))
    liq_points, liq_notes = scoring.score_liquidity(
        reserve, has_market, report.tickers
    )
    top10 = report.holders.get("top10_share_pct")
    hold_points, hold_notes = scoring.score_holders(top10)
    breakdown = report.supply_breakdown or {}
    wallets = breakdown.get("wallets") or []
    if wallets:
        biggest = max(
            wallets, key=lambda w: w.get("pct_of_total_supply") or 0
        )
        if biggest.get("pct_of_total_supply"):
            hold_notes.append(
                "largest labeled non-circulating wallet: %s holds "
                "%.1f%% of total supply" % (
                    biggest.get("label") or biggest.get("address"),
                    biggest["pct_of_total_supply"],
                )
            )
    total_trend = (report.supply_trend or {}).get("total") or {}
    supply_growth_pct = total_trend.get("change_30d_pct")
    volume = report.market.get("volume_24h_usd") or report.onchain.get(
        "volume_24h_usd"
    )
    act_points, act_notes = scoring.score_market_activity(
        volume, bool(report.chart), bool(
            report.onchain.get("fdv_usd") or report.market.get("fdv_usd")
        )
    )
    tr_points, tr_notes = scoring.score_transparency(
        bool(report.coin_id), report.links.get("has_links", False),
        bool(report.categories),
    )
    raw = auth_points + liq_points + hold_points + act_points + tr_points
    flags = {
        "freeze_live": freeze_live,
        "no_exit": (reserve is None and not has_market)
        or (reserve is not None and reserve < scoring.MIN_LIQUIDITY_USD
            and not has_market),
        "thin_liquidity": reserve is not None
        and reserve < scoring.FAIR_LIQUIDITY_USD,
        "live_mint_and_concentrated": mint_live
        and (top10 is None or top10 > 50),
        "holders_unknown": top10 is None,
    }
    if mint_live and supply_growth_pct is not None and supply_growth_pct > 5:
        flags["supply_grew_live_mint"] = supply_growth_pct
        auth_notes.append(
            "total supply grew %.1f%% in 30 days with live mint "
            "authority (CoinGecko total_supply_chart)" % supply_growth_pct
        )
    capped, cap_notes = scoring.apply_caps(raw, flags)
    verdict = scoring.verdict_for(capped)
    reason = ""
    if cap_notes:
        reason = cap_notes[0]
    elif verdict == "GO":
        reason = "authorities renounced, deep liquidity, holders spread"
    elif verdict == "CAUTION":
        reason = "usable but with a named risk in the notes below"
    else:
        reason = "score below 55: no safe case to buy"
    report.score = {
        "raw": raw,
        "final": capped,
        "verdict": verdict,
        "reason": reason,
        "cap_notes": cap_notes,
        "breakdown": [
            ("Authorities (mint + freeze)", auth_points, 30, auth_notes),
            ("Liquidity / exit", liq_points, 25, liq_notes),
            ("Holder concentration", hold_points, 15, hold_notes),
            ("Market activity", act_points, 15, act_notes),
            ("Transparency", tr_points, 15, tr_notes),
        ],
    }
    return report.score


def analyze(client, rpc, raw_input, probe_gated=True):
    """Run the full pipeline for one input string. Returns a Report."""
    report = Report(raw_input)
    if report.input_kind == "address":
        coin = fetch_contract_coin(client, report, raw_input)
        if coin:
            report.coin_id = coin.get("id")
            report.name = coin.get("name")
            report.symbol = coin.get("symbol")
        onchain = fetch_onchain_token(client, report, raw_input)
        if onchain:
            report.name = report.name or onchain.get("name")
            report.symbol = report.symbol or onchain.get("symbol")
            report.coin_id = report.coin_id or onchain.get("coingecko_coin_id")
        if not report.coin_id:
            report.coin_id = resolve_address_via_list(client, report, raw_input)
        if report.coin_id and not coin:
            coin = fetch_coin(client, report, report.coin_id)
            if coin:
                report.name = report.name or coin.get("name")
                report.symbol = report.symbol or coin.get("symbol")
    else:
        coin = resolve_ticker(client, report, raw_input)
        if coin:
            report.coin_id = coin.get("id")
            report.name = coin.get("name")
            report.symbol = coin.get("symbol")
            fetch_coin(client, report, report.coin_id)
            if report.mint_address:
                fetch_onchain_token(client, report, report.mint_address)
    if report.coin_id:
        fetch_chart(client, report, report.coin_id)
        fetch_ohlc(client, report, report.coin_id)
        fetch_supply_charts(client, report, report.coin_id)
        fetch_supply_breakdown(client, report, report.coin_id)
        fetch_tickers(client, report, report.coin_id)
        # Market context first: it resolves the token's peer-group
        # category (real id from /coins/categories), which the
        # megafilter comparables call then reuses.
        fetch_market_context(client, report)
        fetch_comparables_megafilter(client, report, report.coin_id)
    if report.mint_address and probe_gated:
        probe_gated_onchain(client, report, report.mint_address)
        fetch_onchain_pool_events(client, report)
    if report.mint_address:
        fetch_onchain_ohlcv(client, report, report.mint_address)
        fetch_onchain_top_traders(client, report, report.mint_address)
    fetch_solana_rpc(rpc, report)
    build_score(report)
    return report
