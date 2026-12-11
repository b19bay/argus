"""CLI entry point: python -m agent <ticker-or-solana-mint-address>

Examples:
    python -m agent SOL
    python -m agent So11111111111111111111111111111111111111112
    python -m agent quantus --no-gated-probe
    python -m agent --scout-new

The memo is printed to stdout and saved to memos/<SYMBOL>-<YYYY-MM-DD>.md.
Exit code 0 means a memo was produced (even a BLOCK verdict); exit
code 2 means the input could not be resolved to any token at all.
--scout-new lists the newest Solana pools instead of writing a memo.
It works keyless: /onchain new_pools returned HTTP 200 without a key
on 8 Dec 2026.
"""

import argparse
import os
import sys

from . import __version__
from .analyze import analyze, fetch_new_pools, utcnow_iso
from .coingecko import CoinGeckoClient
from .memo import render_memo
from .solana_rpc import SolanaRpcClient


def build_parser():
    parser = argparse.ArgumentParser(
        prog="agent",
        description=(
            "Argus: CoinGecko public API + Solana RPC, "
            "no API key. Prints a due-diligence memo and saves it to memos/."
        ),
    )
    parser.add_argument(
        "query",
        nargs="?",
        default=None,
        help="ticker, CoinGecko id, or Solana mint address (base58)",
    )
    parser.add_argument(
        "--scout-new",
        action="store_true",
        help="list the newest Solana pools instead of writing a memo "
        "(works keyless: new_pools returned HTTP 200 without a key)",
    )
    parser.add_argument(
        "--scout-limit",
        type=int,
        default=10,
        help="pools to list with --scout-new (default: 10)",
    )
    parser.add_argument(
        "--out",
        default="memos",
        help="directory for the saved memo (default: memos)",
    )
    parser.add_argument(
        "--no-gated-probe",
        action="store_true",
        help="skip the key-gated onchain probes (/info, /top_holders, "
        "/pools). Use after reading evidence/endpoint-verification.md: "
        "they return HTTP 401 without a key.",
    )
    parser.add_argument(
        "--min-interval",
        type=float,
        default=None,
        help="seconds between CoinGecko calls (default 15 keyless, 1 with key)",
    )
    parser.add_argument(
        "--version",
        action="version",
        version="argus %s" % __version__,
    )
    return parser


def run_scout(client, limit):
    """--scout-new: print the newest Solana pools, no memo file."""
    result = fetch_new_pools(client, limit=limit)
    status = result.get("status")
    pools = result.get("pools") or []
    print("# Newest Solana pools (CoinGecko /onchain/networks/solana/new_pools)")
    print("")
    print("Fetched: %s UTC, HTTP %s" % (utcnow_iso(), status))
    if status != 200:
        print("")
        print("Not available: the endpoint returns HTTP %s keyless. "
              "Set COINGECKO_API_KEY to unlock it." % status)
        return 1
    if not pools:
        print("")
        print("No pools returned.")
        return 0
    for pool in pools:
        print("")
        print("- %s" % (pool.get("name") or "unknown pool"))
        print("  pool: %s" % pool.get("pool_address"))
        print("  created: %s" % pool.get("pool_created_at"))
        if pool.get("dex"):
            print("  dex: %s" % pool.get("dex"))
        print("  base token: %s %s" % (
            pool.get("base_token_symbol") or "?",
            pool.get("base_token_address") or ""))
        print("  price: $%s, FDV: $%s, market cap: $%s, 24h change: %s%%, reserve: $%s, volume 24h: $%s" % (
            pool.get("price_usd"), pool.get("fdv_usd"),
            pool.get("market_cap_usd"), pool.get("change_24h_pct"),
            pool.get("reserve_usd"), pool.get("volume_h24_usd")))
        print("  buys/sells 24h: %s/%s, buyers/sellers: %s/%s" % (
            pool.get("buys_h24"), pool.get("sells_h24"),
            pool.get("buyers_h24"), pool.get("sellers_h24")))
        if pool.get("base_token_address"):
            print("  Run a full memo on it: python -m agent %s" % (
                pool.get("base_token_address")))
    return 0


def main(argv=None):
    args = build_parser().parse_args(argv)
    client = CoinGeckoClient(min_interval_s=args.min_interval)
    if args.scout_new:
        return run_scout(client, args.scout_limit)
    if not args.query:
        print("ERROR: provide a ticker or mint address, or --scout-new.",
              file=sys.stderr)
        return 2
    rpc = SolanaRpcClient()
    print(
        "argus %s - resolving %r ..." % (
            __version__, args.query
        ),
        file=sys.stderr,
    )
    try:
        report = analyze(
            client, rpc, args.query, probe_gated=not args.no_gated_probe
        )
    except Exception as exc:  # noqa: BLE001 - fatal errors are reported plainly
        print("ERROR: analysis failed: %s" % exc, file=sys.stderr)
        return 1
    calls = {
        "coingecko_made": client.calls_made,
        "coingecko_cached": client.calls_cached,
        "rate_limit_hits": client.rate_limit_hits,
        "rpc_made": rpc.calls_made,
        "rpc_failed": rpc.calls_failed,
        "keyed": bool(client.api_key),
    }
    text = render_memo(report, calls)
    if report.symbol:
        symbol = report.symbol.upper().replace("/", "-")
    elif report.input_kind == "address":
        symbol = "mint-" + report.raw_input[:8]
    else:
        symbol = "unknown"
    date = utcnow_iso()[:10]
    out_dir = args.out
    os.makedirs(out_dir, exist_ok=True)
    memo_path = os.path.join(out_dir, "%s-%s.md" % (symbol, date))
    with open(memo_path, "w", encoding="utf-8") as handle:
        handle.write(text)
    print(text)
    print(
        "Saved memo to %s (CoinGecko calls: %s, RPC calls: %s)"
        % (memo_path, client.calls_made, rpc.calls_made),
        file=sys.stderr,
    )
    if (
        not report.name
        and not report.coin_id
        and not report.onchain
        and not report.rpc_mint
    ):
        print(
            "ERROR: input %r could not be resolved to any token."
            % args.query,
            file=sys.stderr,
        )
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
