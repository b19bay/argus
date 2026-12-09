#!/usr/bin/env python3
"""Probe candidate CoinGecko endpoints keyless, 15 s pacing.

Writes one JSON line per probe to evidence/probe-2026-12-08.jsonl
(status, short excerpt). Never sends a key. Run: python3 probe.py
Takes about 6 minutes for 22 probes.
"""
import json
import os
import time
import urllib.error
import urllib.request

BASE = "https://api.coingecko.com/api/v3"
OUT = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "evidence",
    "probe-2026-12-08.jsonl",
)
QTC = "Bn9oW3GVKQdgNJG5w5P53dbuZfUtAehwFAniZYry68T8"
JUP = "JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN"
WSOL = "So11111111111111111111111111111111111111112"

PROBES = [
    ("coins-tickers-sol", "/coins/solana/tickers", None),
    ("coins-ohlc-sol-7d", "/coins/solana/ohlc",
     {"vs_currency": "usd", "days": "7"}),
    ("coins-contract-qtc", "/coins/solana/contract/" + QTC, None),
    ("coins-supply-breakdown-qtc", "/coins/quantus/supply_breakdown", None),
    ("coins-total-supply-chart-qtc-30d",
     "/coins/quantus/total_supply_chart", {"days": "30", "interval": "daily"}),
    ("coins-circ-supply-chart-qtc-30d",
     "/coins/quantus/circulating_supply_chart", {"days": "30"}),
    ("coins-top-gainers-losers-24h", "/coins/top_gainers_losers",
     {"vs_currency": "usd", "duration": "24h"}),
    ("coins-list-new", "/coins/list/new", None),
    ("coins-categories", "/coins/categories", None),
    ("global", "/global", None),
    ("coins-history-qtc-2026-12-01", "/coins/quantus/history",
     {"date": "01-12-2026"}),
    ("coins-megafilter-solana-mcap",
     "/coins/megafilter",
     {"vs_currency": "usd", "category": "solana-ecosystem",
      "market_cap_usd_min": "1000000", "market_cap_usd_max": "100000000",
      "order": "market_cap_desc", "per_page": "5", "page": "1"}),
    ("simple-price", "/simple/price",
     {"ids": "solana,quantus", "vs_currencies": "usd"}),
    ("simple-token-price-solana", "/simple/token_price/solana",
     {"contract_addresses": QTC, "vs_currencies": "usd"}),
    ("search-trending", "/search/trending", None),
    ("onchain-networks", "/onchain/networks", None),
    ("onchain-dexes-solana", "/onchain/networks/solana/dexes", None),
    ("onchain-simple-token-price-qtc",
     "/onchain/simple/networks/solana/token_price/" + QTC,
     {"include_market_cap": "true", "include_24hr_vol": "true",
      "include_24hr_price_change": "true",
      "include_total_reserve_in_usd": "true"}),
    ("onchain-tokens-multi", "/onchain/networks/solana/tokens/multi/"
     + QTC + "," + JUP, None),
    ("onchain-new-pools-solana", "/onchain/networks/solana/new_pools", None),
    ("onchain-token-ohlcv-qtc-day",
     "/onchain/networks/solana/tokens/" + QTC + "/ohlcv/day",
     {"aggregate": "1", "limit": "7"}),
    ("onchain-top-traders-qtc",
     "/onchain/networks/solana/tokens/" + QTC + "/top_traders", None),
]


def summarize(body):
    try:
        data = json.loads(body)
    except ValueError:
        return {"raw": body[:200]}
    if isinstance(data, dict):
        if "error_message" in data:
            return {"error": data.get("error_message", "")[:200],
                    "code": data.get("error_code")}
        keys = list(data.keys())
        out = {"top_keys": keys[:12]}
        if "tickers" in data:
            out["tickers_count"] = len(data["tickers"])
            out["first_markets"] = [
                t.get("market", {}).get("name") for t in data["tickers"][:5]
            ]
        if "total_supply" in data:
            out["total_supply_points"] = len(data["total_supply"])
            out["first_point"] = data["total_supply"][0] if data["total_supply"] else None
            out["last_point"] = data["total_supply"][-1] if data["total_supply"] else None
        if "circulating_supply" in data:
            out["circ_points"] = len(data["circulating_supply"])
            out["first_point"] = data["circulating_supply"][0] if data["circulating_supply"] else None
            out["last_point"] = data["circulating_supply"][-1] if data["circulating_supply"] else None
        if "data" in data and isinstance(data["data"], list):
            out["data_len"] = len(data["data"])
            if data["data"]:
                first = data["data"][0]
                if isinstance(first, dict):
                    out["first_item_keys"] = list(first.keys())[:10]
                    attrs = first.get("attributes") or {}
                    out["first_attrs"] = {k: str(v)[:80] for k, v in list(attrs.items())[:6]}
        if "coins" in data:
            out["coins_count"] = len(data["coins"])
            out["first_coins"] = [c.get("id") for c in data["coins"][:5]]
        return out
    if isinstance(data, list):
        out = {"list_len": len(data)}
        if data and isinstance(data[0], list):
            out["first_candle"] = data[0]
            out["last_candle"] = data[-1]
        elif data and isinstance(data[0], dict):
            out["first_keys"] = list(data[0].keys())[:12]
            out["first_item"] = {k: str(v)[:60] for k, v in list(data[0].items())[:6]}
        return out
    return {"type": str(type(data))}


def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    seen = set()
    if os.path.exists(OUT):
        with open(OUT, "r", encoding="utf-8") as fh:
            for line in fh:
                try:
                    seen.add(json.loads(line)["name"])
                except (ValueError, KeyError):
                    pass
    with open(OUT, "a", encoding="utf-8") as fh:
        for name, path, params in PROBES:
            if name in seen:
                print("skip (done): %s" % name, flush=True)
                continue
            url = BASE + path
            if params:
                url += "?" + "&".join("%s=%s" % (k, v) for k, v in params.items())
            req = urllib.request.Request(url, headers={
                "Accept": "application/json",
                "User-Agent": "argus/0.1 (endpoint probe, keyless)",
            })
            try:
                with urllib.request.urlopen(req, timeout=25) as resp:
                    body = resp.read().decode("utf-8", "replace")
                    rec = {"name": name, "url": url, "status": resp.status,
                           "summary": summarize(body)}
            except urllib.error.HTTPError as exc:
                body = exc.read().decode("utf-8", "replace")
                rec = {"name": name, "url": url, "status": exc.code,
                       "summary": summarize(body)}
                if exc.code == 429:
                    wait = exc.headers.get("Retry-After")
                    try:
                        time.sleep(int(wait))
                    except (TypeError, ValueError):
                        time.sleep(60)
            except Exception as exc:  # noqa: BLE001 - record transport errors
                rec = {"name": name, "url": url, "status": None,
                       "summary": {"transport_error": str(exc)}}
            fh.write(json.dumps(rec) + "\n")
            fh.flush()
            print("%s -> %s" % (name, rec["status"]), flush=True)
            time.sleep(15)
    print("done, results in %s" % OUT, flush=True)


if __name__ == "__main__":
    main()
