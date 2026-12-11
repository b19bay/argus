"""Render a due-diligence memo as Markdown.

The same text goes to stdout and to the memo file, so the terminal
output the video stage renders is identical to the saved memo. Every
number cites its source endpoint and fetch time. Missing data is
written out as unavailable with the reason.
"""

from .analyze import utcnow_iso
import math


def _fmt_usd(value):
    if value is None:
        return "tidak tersedia"
    if abs(value) >= 1_000_000_000:
        return "$%.2fB" % (value / 1_000_000_000)
    if abs(value) >= 1_000_000:
        return "$%.2fM" % (value / 1_000_000)
    if abs(value) >= 1_000:
        return "$%.2fK" % (value / 1_000)
    return "$%.4f" % value


def _fmt_price(value):
    if value is None:
        return "tidak tersedia"
    if value == 0:
        return "$0"
    if abs(value) >= 100:
        return "$%.2f" % value
    if abs(value) >= 1:
        return "$%.4f" % value
    # Tiny prices need more decimals, or a 7 day high and low both
    # round to the same $0.000002. Show 3 significant digits.
    places = max(6, -math.floor(math.log10(abs(value))) + 2)
    return "$%.*f" % (places, value)


def _fmt_pct(value):
    if value is None:
        return "tidak tersedia"
    return "%+.2f%%" % value


def _fmt_num(value):
    if value is None:
        return "tidak tersedia"
    return "{:,.0f}".format(value)


def render_memo(report, calls):
    """Build the memo text for a finished Report."""
    s = report.score or {}
    verdict = s.get("verdict", "BLOCK")
    lines = []
    lines.append("# Due Diligence Memo: %s (%s)" % (
        report.name or "unknown token",
        (report.symbol or "?").upper(),
    ))
    lines.append("")
    lines.append("Input: `%s` (%s)" % (report.raw_input, report.input_kind))
    lines.append("Generated: %s UTC" % utcnow_iso())
    lines.append("")
    lines.append("## DECISION: %s - %s" % (verdict, s.get("reason", "")))
    lines.append("")
    lines.append(
        "Score: %s / 100 (raw %s). Bands: 85-100 GO, 55-84 CAUTION, "
        "below 55 BLOCK. This memo is research, not financial advice." % (
            s.get("final", 0), s.get("raw", 0)
        )
    )
    lines.append("")
    lines.append("## Score breakdown")
    lines.append("")
    for label, points, max_points, notes in s.get("breakdown", []):
        lines.append("### %s: %s / %s" % (label, points, max_points))
        for note in notes:
            lines.append("- %s" % note)
        lines.append("")
    for cap in s.get("cap_notes", []):
        lines.append("Hard cap applied: %s" % cap)
    if s.get("cap_notes"):
        lines.append("")

    m = report.market
    o = report.onchain
    # Coin market data is primary for price, cap, FDV, and volume: it
    # describes the coin itself. Onchain token data (Wrapped SOL for a
    # SOL query, for example) fills gaps only when the coin has no id.
    def _pick(coin_value, onchain_value):
        if coin_value is not None:
            return coin_value, "CoinGecko /coins/{id}"
        return onchain_value, "CoinGecko /onchain/.../tokens/{address}"
    lines.append("## Market data")
    lines.append("")
    lines.append("| Field | Value | Source |")
    lines.append("| --- | --- | --- |")
    price, price_src = _pick(m.get("price_usd"), o.get("price_usd"))
    lines.append("| Price | %s | %s |" % (_fmt_price(price), price_src))
    mcap, mcap_src = _pick(m.get("market_cap_usd"), o.get("market_cap_usd"))
    lines.append("| Market cap | %s | %s |" % (_fmt_usd(mcap), mcap_src))
    fdv, fdv_src = _pick(m.get("fdv_usd"), o.get("fdv_usd"))
    lines.append("| FDV | %s | %s |" % (_fmt_usd(fdv), fdv_src))
    vol, vol_src = _pick(m.get("volume_24h_usd"), o.get("volume_24h_usd"))
    lines.append("| Volume 24h | %s | %s |" % (_fmt_usd(vol), vol_src))
    lines.append("| Price change 24h | %s | CoinGecko /coins/{id} |" % (
        _fmt_pct(m.get("price_change_24h_pct")),
    ))
    lines.append("| Price change 1h | %s | CoinGecko /coins/{id} |" % (
        _fmt_pct(m.get("change_1h_pct")),
    ))
    lines.append("| Price change 7d | %s | CoinGecko /coins/{id} market_chart |" % (
        _fmt_pct(
            (report.chart.get("change_7d_pct")
             if report.chart else m.get("price_change_7d_pct"))
        ),
    ))
    lines.append("| Price change 30d | %s | CoinGecko /coins/{id} market_chart |" % (
        _fmt_pct(
            (report.chart.get("change_30d_pct")
             if report.chart else m.get("price_change_30d_pct"))
        ),
    ))
    lines.append("| 24h high / low | %s / %s | CoinGecko /coins/{id} |" % (
        _fmt_price(m.get("high_24h_usd")), _fmt_price(m.get("low_24h_usd"))))
    ath_date = (m.get("ath_date") or "")[:10] or "tanggal tidak tersedia"
    atl_date = (m.get("atl_date") or "")[:10] or "tanggal tidak tersedia"
    lines.append("| ATH | %s (%s) on %s | CoinGecko /coins/{id} |" % (
        _fmt_price(m.get("ath_usd")), _fmt_pct(m.get("ath_change_pct")),
        ath_date,
    ))
    lines.append("| ATL | %s (%s) on %s | CoinGecko /coins/{id} |" % (
        _fmt_price(m.get("atl_usd")), _fmt_pct(m.get("atl_change_pct")),
        atl_date,
    ))
    lines.append("| Circulating supply | %s | CoinGecko /coins/{id} |" % (
        _fmt_num(m.get("circulating_supply")),
    ))
    lines.append("| Total supply | %s | CoinGecko /coins/{id} |" % (
        _fmt_num(m.get("total_supply")),
    ))
    lines.append("| Max supply | %s | CoinGecko /coins/{id} |" % (
        _fmt_num(m.get("max_supply")),
    ))
    rank = m.get("market_cap_rank")
    lines.append("| Market cap rank | %s | CoinGecko /coins/{id} |" % (
        ("#%s" % rank) if rank else "tidak tersedia",
    ))
    lines.append("")

    links = report.links or {}
    shown_links = []
    if links.get("homepage"):
        shown_links.append("Homepage: %s" % links["homepage"])
    if links.get("twitter"):
        shown_links.append("Twitter: @%s" % links["twitter"])
    if links.get("telegram"):
        shown_links.append("Telegram: %s" % links["telegram"])
    if links.get("subreddit"):
        shown_links.append("Subreddit: %s" % links["subreddit"])
    if links.get("github"):
        shown_links.append("GitHub: %s" % links["github"])
    if links.get("blockchain_site"):
        shown_links.append("Explorer: %s" % links["blockchain_site"])
    if links.get("whitepaper"):
        shown_links.append("Whitepaper: %s" % links["whitepaper"])
    lines.append("## Links (CoinGecko /coins/{id})")
    lines.append("")
    if shown_links:
        for item in shown_links:
            lines.append("- %s" % item)
    else:
        lines.append("No public links listed.")
    lines.append("")

    if report.chart:
        c = report.chart
        lines.append("## Price history (30 days, %s)" % (
            c.get("source") or "CoinGecko /coins/{id}/market_chart"))
        lines.append("")
        lines.append("- Points: %s" % c.get("points"))
        lines.append("- Start (30d ago): %s" % _fmt_price(c.get("start_price_usd")))
        lines.append("- End (now): %s" % _fmt_price(c.get("end_price_usd")))
        lines.append("- 30d high / low: %s / %s" % (
            _fmt_price(c.get("high_30d_usd")), _fmt_price(c.get("low_30d_usd"))))
        lines.append("- 7d high / low: %s / %s" % (
            _fmt_price(c.get("high_7d_usd")), _fmt_price(c.get("low_7d_usd"))))
        lines.append("")
    else:
        lines.append("## Price history (30 days)")
        lines.append("")
        lines.append("Tidak tersedia: market chart could not be fetched.")
        lines.append("")

    lines.append("## Volatility (7 days, CoinGecko /coins/{id}/ohlc)")
    lines.append("")
    if report.ohlc:
        # NOTE: do not reuse the name "o" here: it already holds
        # report.onchain above, and the onchain section below reads
        # it. Shadowing it made the reserve print "tidak tersedia"
        # while the score used the real reserve.
        ohlc_data = report.ohlc
        gran = ohlc_data.get("granularity_hours")
        gran_txt = ("%s h" % gran) if gran else "unknown granularity"
        days_txt = ohlc_data.get("days") or "?"
        lines.append("- Candles: %s (%s each, grouped into %s days)" % (
            ohlc_data.get("candles"), gran_txt, days_txt))
        lines.append("- Biggest single-day move up: %s" % _fmt_pct(
            ohlc_data.get("max_daily_move_up_pct")))
        lines.append("- Biggest single-day move down: %s" % _fmt_pct(
            ohlc_data.get("max_daily_move_down_pct")))
        lines.append("- Widest daily range: %s (average %s)" % (
            _fmt_pct(ohlc_data.get("max_daily_range_pct")),
            _fmt_pct(ohlc_data.get("avg_daily_range_pct"))))
        lines.append("- 7d high / low: %s / %s" % (
            _fmt_price(ohlc_data.get("high_7d_usd")), _fmt_price(ohlc_data.get("low_7d_usd"))))
        pos = ohlc_data.get("position_in_7d_range_pct")
        if pos is not None:
            lines.append("- Current price sits %.0f%% up the 7 day range" % pos)
    else:
        lines.append("Tidak tersedia: OHLC candles could not be fetched.")
    lines.append("")

    lines.append("## Why did it move (market context)")
    lines.append("")
    ctx = report.market_context or {}
    cat = ctx.get("category") or {}
    glob = ctx.get("global") or {}
    gl = ctx.get("gainers_losers") or {}
    trend = ctx.get("trending") or {}
    token_24h = m.get("price_change_24h_pct")
    token_7d = (
        report.chart.get("change_7d_pct")
        if report.chart else m.get("price_change_7d_pct")
    )
    token_30d = (
        report.chart.get("change_30d_pct")
        if report.chart else m.get("price_change_30d_pct")
    )
    lines.append("- Token 24h / 7d / 30d: %s / %s / %s" % (
        _fmt_pct(token_24h), _fmt_pct(token_7d), _fmt_pct(token_30d)))
    if cat:
        lines.append("- Category %s 24h: %s (volume 24h %s)" % (
            cat.get("name"), _fmt_pct(cat.get("market_cap_change_24h_pct")),
            _fmt_usd(cat.get("volume_24h_usd"))))
    else:
        lines.append("- Category context: tidak tersedia.")
    if glob:
        fear = glob.get("fear_greed_value")
        lines.append("- Whole market 24h: %s; BTC dominance %s; fear and greed %s (%s)" % (
            _fmt_pct(glob.get("market_cap_change_24h_pct")),
            ("%s%%" % glob.get("btc_dominance_pct"))
            if glob.get("btc_dominance_pct") is not None else "tidak tersedia",
            fear if fear is not None else "tidak tersedia",
            glob.get("fear_greed_sentiment") or "tidak tersedia",
        ))
    else:
        lines.append("- Whole market context: tidak tersedia.")
    if gl.get("available"):
        if gl.get("side"):
            lines.append("- In today's top 30 %s (24h %s)" % (
                gl["side"].replace("top_", ""),
                _fmt_pct(gl.get("change_24h_pct"))))
        else:
            lines.append("- Not in today's top 30 gainers or losers.")
    else:
        # No negative assertion when the call failed (401 keyless):
        # absence of data is not evidence of absence.
        lines.append("- Gainers/losers context: tidak tersedia "
                     "(GET /coins/top_gainers_losers 401 keyless).")
    if trend.get("available"):
        if trend.get("is_trending"):
            lines.append("- Trending in CoinGecko search today (rank %s)." % (
                trend.get("rank")))
        else:
            lines.append("- Not trending in CoinGecko search today.")
    else:
        lines.append("- Trending context: tidak tersedia "
                     "(GET /search/trending failed).")
    up = m.get("sentiment_up_pct")
    down = m.get("sentiment_down_pct")
    if up is not None or down is not None:
        lines.append("- Community sentiment: %s%% up / %s%% down (CoinGecko votes)" % (
            ("%.1f" % up) if up is not None else "tidak tersedia",
            ("%.1f" % down) if down is not None else "tidak tersedia",
        ))
    else:
        lines.append("- Community sentiment: tidak tersedia (no CoinGecko votes).")
    read = "not enough data to say whether the move is token-specific."
    if token_24h is not None:
        if abs(token_24h) < 2:
            read = "quiet day: the token barely moved in 24h."
        else:
            cat_change = cat.get("market_cap_change_24h_pct")
            glob_change = glob.get("market_cap_change_24h_pct")

            def _moves_with(token, ref):
                if token is None or ref is None:
                    return False
                if (token >= 0) != (ref >= 0):
                    return False
                return (abs(token) <= 2 * abs(ref)
                        and abs(token - ref) <= 3)

            if _moves_with(token_24h, cat_change):
                read = "moves with its category today."
            elif _moves_with(token_24h, glob_change):
                read = "moves with the whole market today."
            else:
                read = ("token-specific move: bigger than its category "
                        "and the market today.")
    lines.append("- Read: %s" % read)
    lines.append("")

    lines.append("## Onchain liquidity (Solana)")
    lines.append("")
    if o.get("price_usd") is not None:
        lines.append("- Onchain price: %s" % _fmt_price(o.get("price_usd")))
        lines.append("  Source: CoinGecko /onchain/networks/solana/tokens/{address}")
    reserve = o.get("total_reserve_usd")
    if reserve is not None:
        band = (
            "deep (above $250K)" if reserve >= 250_000
            else "fair ($10K-250K)" if reserve >= 10_000
            else "thin (below $10K)"
        )
        lines.append("- Total reserve across pools: %s (%s)" % (
            _fmt_usd(reserve), band))
        lines.append("  Source: CoinGecko /onchain/networks/solana/tokens/{address}")
    else:
        lines.append("- Total reserve: tidak tersedia.")
        if report.onchain_status is not None:
            lines.append("  GET /onchain/networks/solana/tokens/{address} returned")
            lines.append("  HTTP %s in this run." % report.onchain_status)
    lines.append("- Top pool breakdown: tidak tersedia via public API tanpa kunci.")
    gated_pools = (report.gated or {}).get("top_pools") or {}
    if gated_pools.get("status") is not None:
        lines.append("  The /tokens/{address}/pools endpoint returned HTTP %s" % (
            gated_pools["status"]))
        lines.append("  in this run (see evidence/endpoint-verification.md).")
    else:
        lines.append("  The /tokens/{address}/pools and /pools/{address} endpoints")
        lines.append("  return HTTP 401 keyless (see evidence/endpoint-verification.md).")
    lines.append("")

    lines.append("## Trading venues (CoinGecko /coins/{id}/tickers)")
    lines.append("")
    tick = report.tickers or {}
    if tick.get("count"):
        # count is the tickers returned on page 1 (100 per page),
        # not a total venue count; say so.
        lines.append("- Tickers returned: %s on page 1 (%s trusted green, %s stale, %s anomalous)" % (
            tick["count"], tick.get("trusted_green", 0),
            tick.get("stale", 0), tick.get("anomaly", 0)))
        if tick.get("median_spread_pct") is not None:
            lines.append("- Median bid-ask spread: %.2f%%" % (
                tick["median_spread_pct"]))
        lines.append("- Top venues by volume:")
        for venue in (tick.get("top") or [])[:5]:
            lines.append("  - %s %s/%s: volume 24h %s, trust %s, spread %s" % (
                venue.get("market"), venue.get("base"), venue.get("target"),
                _fmt_usd(venue.get("volume_usd")),
                venue.get("trust_score") or "tidak tersedia",
                ("%.2f%%" % venue["spread_pct"])
                if venue.get("spread_pct") is not None else "tidak tersedia",
            ))
        top0 = (tick.get("top") or [{}])[0]
        if top0.get("cost_to_move_up_usd") is not None:
            lines.append("- Cost to move price 2%% up / down on %s: %s / %s" % (
                top0.get("market"),
                _fmt_usd(top0.get("cost_to_move_up_usd")),
                _fmt_usd(top0.get("cost_to_move_down_usd")),
            ))
        lines.append("  Source: %s" % tick.get("source"))
    else:
        lines.append("Tidak tersedia: no venue data fetched.")
    lines.append("")

    lines.append("## Solana mint checks (public RPC, independent second source)")
    lines.append("")
    lines.append("Mint: `%s`" % (report.mint_address or "unknown"))
    if getattr(report, "mint_note", None):
        lines.append("Note: %s" % report.mint_note)
    if report.rpc_mint:
        mint = report.rpc_mint
        program = (
            "Token-2022" if mint.get("is_token_2022") else "classic SPL Token"
        )
        lines.append("- Program: %s (`%s`)" % (program, mint.get("owner_program")))
        lines.append("- Decimals: %s" % mint.get("decimals"))
        lines.append("- Supply (raw, RPC): %s" % mint.get("supply_raw"))
        if str(mint.get("supply_raw")) == "0":
            lines.append("  Note: RPC reports supply 0 for this mint (observed")
            lines.append("  repeatedly); holder share uses CoinGecko supply")
            lines.append("  instead when available.")
        if getattr(report, "supply_note", None):
            lines.append("- %s" % report.supply_note)
        lines.append("- Mint authority: %s" % (
            mint.get("mint_authority") or "null (renounced)"))
        lines.append("- Freeze authority: %s" % (
            mint.get("freeze_authority") or "null (renounced)"))
        exts = mint.get("extensions")
        if exts:
            names = []
            for ext in exts:
                if isinstance(ext, dict):
                    names.append(str(ext.get("extension", ext)))
                else:
                    names.append(str(ext))
            lines.append("- Token-2022 extensions: %s" % ", ".join(names))
            risky = [n for n in names if any(
                k in n for k in
                ("transferFee", "permanentDelegate", "nonTransferable")
            )]
            if risky:
                lines.append(
                    "  WARNING: risky extension present: %s" % ", ".join(risky))
        elif mint.get("is_token_2022"):
            lines.append("- Token-2022 extensions: none reported")
        else:
            lines.append("- Token-2022 extensions: not applicable (classic SPL)")
        lines.append("  Source: Solana RPC getAccountInfo, "
                     "https://api.mainnet-beta.solana.com")
    else:
        lines.append("- Mint info: tidak tersedia. %s" % (
            report.rpc_mint_error or "no mint address"))
    lines.append("")

    lines.append("## Holder concentration")
    lines.append("")
    if report.holders.get("top10_share_pct") is not None:
        lines.append("- Top 10 holders: %.1f%% of supply" % (
            report.holders["top10_share_pct"]))
        lines.append("  Total supply used: %s (%s)" % (
            _fmt_num(report.holders.get("total_supply")),
            report.holders.get("total_supply_source"),
        ))
        for entry in report.holders.get("top10", [])[:5]:
            lines.append("  - `%s`: %s" % (
                entry.get("address"), _fmt_num(entry.get("ui_amount"))))
        lines.append("  Note: %s" % report.holders.get("note", ""))
        lines.append("  Source: %s" % (
            report.holders.get("source")
            or "Solana RPC getTokenLargestAccounts"))
    else:
        lines.append("- Top 10 holder share: tidak tersedia.")
        if report.holders_error:
            lines.append("  Reason: %s" % report.holders_error)
    if (report.holders.get("source") or "").startswith("CoinGecko"):
        lines.append(
            "- CoinGecko top holders: used as the holder source in this run.")
    else:
        lines.append(
            "- CoinGecko top holders: tidak tersedia via public API tanpa kunci.")
    gated_holders = (report.gated or {}).get("top_holders") or {}
    if gated_holders.get("status") is not None:
        lines.append("  The /tokens/{address}/top_holders endpoint returned HTTP %s" % (
            gated_holders["status"]))
        lines.append("  in this run (see evidence/endpoint-verification.md).")
    else:
        lines.append("  The /tokens/{address}/top_holders endpoint returns HTTP 401")
        lines.append("  keyless (see evidence/endpoint-verification.md).")
    lines.append("")

    lines.append("## Supply trend (30 days)")
    lines.append("")
    trend = report.supply_trend or {}
    total = trend.get("total") or {}
    circ = trend.get("circulating") or {}
    if total:
        lines.append("- Total supply: %s -> %s (%s in 30 days)" % (
            _fmt_num(total.get("start")), _fmt_num(total.get("end")),
            _fmt_pct(total.get("change_30d_pct"))))
        lines.append("  Source: CoinGecko /coins/{id}/total_supply_chart")
    else:
        lines.append("- Total supply trend: tidak tersedia (key-gated, see Not available).")
    if circ:
        lines.append("- Circulating supply: %s -> %s (%s in 30 days)" % (
            _fmt_num(circ.get("start")), _fmt_num(circ.get("end")),
            _fmt_pct(circ.get("change_30d_pct"))))
        lines.append("  Source: CoinGecko /coins/{id}/circulating_supply_chart")
    else:
        lines.append("- Circulating supply trend: tidak tersedia (key-gated, see Not available).")
    breakdown = report.supply_breakdown or {}
    wallets = breakdown.get("wallets") or []
    if wallets:
        lines.append("- Labeled non-circulating wallets (CoinGecko /coins/{id}/supply_breakdown):")
        for wallet in wallets:
            lines.append("  - %s: %s (%.1f%% of total supply)%s" % (
                wallet.get("label") or wallet.get("address"),
                _fmt_num(wallet.get("balance")),
                wallet.get("pct_of_total_supply") or 0,
                " ANOMALY" if wallet.get("anomaly") else "",
            ))
    lines.append("")

    lines.append("## Top traders (CoinGecko onchain top_traders, key-only)")
    lines.append("")
    if report.top_traders:
        for trader in report.top_traders:
            lines.append("- `%s`: realized PnL %s, buys %s (%s), sells %s (%s)" % (
                trader.get("address"),
                _fmt_usd(trader.get("realized_pnl_usd")),
                trader.get("total_buy_count"),
                _fmt_usd(trader.get("total_buy_usd")),
                trader.get("total_sell_count"),
                _fmt_usd(trader.get("total_sell_usd")),
            ))
    else:
        lines.append("Tidak tersedia: key-gated (see Not available), or the token is not supported (beta, created after 1 Sep 2023 only).")
    lines.append("")

    lines.append("## Pool liquidity events (CoinGecko onchain, key-only)")
    lines.append("")
    events = report.pool_events or {}
    if events:
        lines.append("- Top pool: `%s`" % events.get("pool_address"))
        lines.append("- Recent events seen: %s (adds %s, removes %s)" % (
            events.get("events_seen"), events.get("adds"), events.get("removes")))
        lines.append("- Liquidity added: %s; removed: %s" % (
            _fmt_usd(events.get("added_usd")), _fmt_usd(events.get("removed_usd"))))
        if events.get("last_remove_ts"):
            lines.append("- Last removal block timestamp: %s" % (
                events.get("last_remove_ts")))
        if (events.get("removed_usd") or 0) > 0:
            lines.append("  Note: liquidity was removed from the top pool; check the amounts above before trusting the reserve.")
    else:
        lines.append("Tidak tersedia: key-gated (see Not available), or no top pool address from the gated pools probe.")
    lines.append("")

    comp_filter = (
        report.comparables_filter
        or "CoinGecko /coins/markets, category solana-ecosystem"
    )
    lines.append("## Comparables (%s)" % comp_filter)
    lines.append("")
    if report.comparables:
        lines.append("| Token | Price | Market cap | FDV | Volume 24h | 7d | 30d |")
        lines.append("| --- | --- | --- | --- | --- | --- | --- |")
        for peer in report.comparables:
            lines.append("| %s (%s) | %s | %s | %s | %s | %s | %s |" % (
                peer.get("name"), peer.get("symbol"),
                _fmt_price(peer.get("price_usd")),
                _fmt_usd(peer.get("market_cap_usd")),
                _fmt_usd(peer.get("fdv_usd")),
                _fmt_usd(peer.get("volume_24h_usd")),
                _fmt_pct(peer.get("change_7d_pct")),
                _fmt_pct(peer.get("change_30d_pct")),
            ))
        lines.append("")
        lines.append("Stablecoins are excluded from comparables.")
    else:
        lines.append("Tidak tersedia: no comparable tokens fetched.")
    lines.append("")

    if report.unavailable:
        lines.append("## Not available (and why)")
        lines.append("")
        for gap in report.unavailable:
            lines.append("- %s: %s" % (gap["item"], gap["reason"]))
        lines.append("")

    lines.append("## Sources (endpoint + fetch time UTC)")
    lines.append("")
    seen_sources = set()
    for src in report.sources:
        key = (src["endpoint"], src["status"])
        if key in seen_sources:
            continue
        seen_sources.add(key)
        lines.append("- %s - HTTP %s - %s" % (
            src["endpoint"], src["status"], src["fetched_at_utc"]))
    lines.append("- Solana RPC https://api.mainnet-beta.solana.com - "
                 "getAccountInfo + getTokenLargestAccounts")
    lines.append("")
    lines.append("## Call budget this run")
    lines.append("")
    lines.append("- CoinGecko calls made: %s (cached: %s, rate limit hits: %s)" % (
        calls.get("coingecko_made", 0),
        calls.get("coingecko_cached", 0),
        calls.get("rate_limit_hits", 0),
    ))
    lines.append("- Solana RPC calls made: %s (failed: %s)" % (
        calls.get("rpc_made", 0), calls.get("rpc_failed", 0)))
    if calls.get("keyed"):
        lines.append("- Pacing: 1 s between calls (Analyst Pro key, "
                     "500 calls per minute limit).")
    else:
        lines.append("- Pacing: max 4 CoinGecko calls per minute, 15 s between calls.")
    lines.append("")
    lines.append("Data provided by CoinGecko.")
    lines.append("")
    lines.append(
        "Disclaimer: this memo is automated research for a hackathon demo. "
        "It is not financial advice, not an offer to buy or sell, and the "
        "score is only as good as the public data it could fetch. "
        "Verify everything independently before any decision."
    )
    lines.append("")
    return "\n".join(lines)
