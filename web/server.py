"""Argus Web UI server (Python stdlib only, no new dependencies).

Run from the repo root:

    python web/server.py

Then open http://127.0.0.1:8080/ in a browser. Paste a ticker or a
Solana contract address, click Cek, and the memo appears. No private
key or seed phrase is ever asked for, anywhere.

The server reuses the agent pipeline in agent/ (analyze, render_memo,
CoinGeckoClient, SolanaRpcClient). A check runs in a background
thread because the keyless CoinGecko pacing makes one memo take
about 3-4 minutes; the browser polls the job status. Only one check
runs at a time, so the shared per-minute budget is respected.
"""

import argparse
import html
import json
import math
import os
import re
import sys
import threading
import time
import uuid
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

WEB_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(WEB_DIR)
MEMO_DIR = os.path.join(REPO_ROOT, "memos")
sys.path.insert(0, REPO_ROOT)

from agent import __version__  # noqa: E402
from agent.analyze import analyze, fetch_new_pools, utcnow_iso  # noqa: E402
from agent.coingecko import CoinGeckoClient  # noqa: E402
from agent.memo import render_memo  # noqa: E402
from agent.solana_rpc import SolanaRpcClient  # noqa: E402

DEFAULT_PORT = 8080
MEMO_FILE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*\.md$")
SCORE_RE = re.compile(r"Score:\s*(\d+)\s*/\s*100")
VERDICT_RE = re.compile(r"## DECISION:\s*(\w+)")
TITLE_RE = re.compile(r"# Due Diligence Memo:\s*(.+)")

# One check at a time: the keyless CoinGecko budget is shared per IP.
CHECK_LOCK = threading.Lock()
JOBS = {}
JOBS_LOCK = threading.Lock()


def key_active():
    return bool(os.environ.get("COINGECKO_API_KEY", "").strip())


def fmt_usd(value):
    if value is None:
        return None
    if abs(value) >= 1_000_000_000:
        return "$%.2fB" % (value / 1_000_000_000)
    if abs(value) >= 1_000_000:
        return "$%.2fM" % (value / 1_000_000)
    if abs(value) >= 1_000:
        return "$%.2fK" % (value / 1_000)
    return "$%.4f" % value


def fmt_price(value):
    if value is None:
        return None
    if value == 0:
        return "$0"
    if abs(value) >= 100:
        return "$%.2f" % value
    if abs(value) >= 1:
        return "$%.4f" % value
    places = max(6, -math.floor(math.log10(abs(value))) + 2)
    return "$%.*f" % (places, value)


def fmt_pct(value):
    if value is None:
        return None
    return "%+.2f%%" % value


def fmt_num(value):
    if value is None:
        return None
    return "{:,.0f}".format(value)


def compute_read(report):
    """Same verdict-read rules as the memo (see agent/memo.py)."""
    token_24h = report.market.get("price_change_24h_pct")
    if token_24h is None:
        return "not enough data to say whether the move is token-specific."
    if abs(token_24h) < 2:
        return "quiet day: the token barely moved in 24h."
    ctx = report.market_context or {}
    cat = ctx.get("category") or {}
    glob = ctx.get("global") or {}
    cat_change = cat.get("market_cap_change_24h_pct")
    glob_change = glob.get("market_cap_change_24h_pct")

    def moves_with(token, ref):
        if token is None or ref is None:
            return False
        if (token >= 0) != (ref >= 0):
            return False
        return abs(token) <= 2 * abs(ref) and abs(token - ref) <= 3

    if moves_with(token_24h, cat_change):
        return "moves with its category today."
    if moves_with(token_24h, glob_change):
        return "moves with the whole market today."
    return "token-specific move: bigger than its category and the market today."


def report_to_dict(report, calls, memo_text, memo_file):
    """Serialize a finished Report for the browser. None stays None,
    so the UI can print 'tidak tersedia' instead of inventing a value.
    """
    score = report.score or {}
    market = report.market or {}
    onchain = report.onchain or {}
    chart = report.chart or {}
    ohlc = report.ohlc or {}
    ctx = report.market_context or {}
    tickers = report.tickers or {}
    rpc_mint = report.rpc_mint or {}
    holders = report.holders or {}
    breakdown = []
    for label, points, max_points, notes in score.get("breakdown", []):
        breakdown.append({
            "label": label,
            "points": points,
            "max": max_points,
            "notes": notes or [],
        })
    extensions = []
    for ext in rpc_mint.get("extensions") or []:
        if isinstance(ext, dict):
            extensions.append(str(ext.get("extension", ext)))
        else:
            extensions.append(str(ext))
    return {
        "name": report.name,
        "symbol": report.symbol,
        "mint_address": report.mint_address,
        "mint_note": getattr(report, "mint_note", None),
        "input_kind": report.input_kind,
        "raw_input": report.raw_input,
        "coin_id": report.coin_id,
        "categories": report.categories or [],
        "generated_at_utc": utcnow_iso(),
        "score": {
            "raw": score.get("raw"),
            "final": score.get("final"),
            "verdict": score.get("verdict"),
            "reason": score.get("reason"),
            "cap_notes": score.get("cap_notes") or [],
            "breakdown": breakdown,
        },
        "market": {
            "price_usd": market.get("price_usd"),
            "market_cap_usd": market.get("market_cap_usd"),
            "fdv_usd": market.get("fdv_usd"),
            "volume_24h_usd": market.get("volume_24h_usd"),
            "change_24h_pct": market.get("price_change_24h_pct"),
            "change_7d_pct": (
                chart.get("change_7d_pct")
                if chart else market.get("price_change_7d_pct")
            ),
            "change_30d_pct": (
                chart.get("change_30d_pct")
                if chart else market.get("price_change_30d_pct")
            ),
            "ath_usd": market.get("ath_usd"),
            "ath_change_pct": market.get("ath_change_pct"),
            "circulating_supply": market.get("circulating_supply"),
            "total_supply": market.get("total_supply"),
            "max_supply": market.get("max_supply"),
            "last_updated": market.get("last_updated"),
        },
        "chart": {
            "points": chart.get("points"),
            "start_price_usd": chart.get("start_price_usd"),
            "end_price_usd": chart.get("end_price_usd"),
            "change_30d_pct": chart.get("change_30d_pct"),
            "change_7d_pct": chart.get("change_7d_pct"),
            "high_30d_usd": chart.get("high_30d_usd"),
            "low_30d_usd": chart.get("low_30d_usd"),
            "high_7d_usd": chart.get("high_7d_usd"),
            "low_7d_usd": chart.get("low_7d_usd"),
            "source": chart.get("source"),
        },
        "ohlc": {
            "candles": ohlc.get("candles"),
            "max_up_pct": ohlc.get("max_daily_move_up_pct"),
            "max_down_pct": ohlc.get("max_daily_move_down_pct"),
            "max_range_pct": ohlc.get("max_daily_range_pct"),
            "avg_range_pct": ohlc.get("avg_daily_range_pct"),
            "high_7d_usd": ohlc.get("high_7d_usd"),
            "low_7d_usd": ohlc.get("low_7d_usd"),
            "position_in_range_pct": ohlc.get("position_in_7d_range_pct"),
        },
        "why": {
            "category": ctx.get("category") or None,
            "global": ctx.get("global") or None,
            "gainers_losers": ctx.get("gainers_losers") or None,
            "trending": ctx.get("trending") or None,
            "read": compute_read(report),
        },
        "onchain": {
            "price_usd": onchain.get("price_usd"),
            "fdv_usd": onchain.get("fdv_usd"),
            "market_cap_usd": onchain.get("market_cap_usd"),
            "reserve_usd": onchain.get("total_reserve_usd"),
            "volume_24h_usd": onchain.get("volume_24h_usd"),
            "total_supply": onchain.get("total_supply"),
            "status": report.onchain_status,
        },
        "tickers": {
            "count": tickers.get("count"),
            "trusted_green": tickers.get("trusted_green"),
            "stale": tickers.get("stale"),
            "anomaly": tickers.get("anomaly"),
            "median_spread_pct": tickers.get("median_spread_pct"),
            "top": tickers.get("top") or [],
            "source": tickers.get("source"),
        },
        "rpc": {
            "program": (
                "Token-2022" if rpc_mint.get("is_token_2022")
                else ("classic SPL Token" if rpc_mint else None)
            ),
            "owner_program": rpc_mint.get("owner_program"),
            "decimals": rpc_mint.get("decimals"),
            "supply_raw": rpc_mint.get("supply_raw"),
            "mint_authority": rpc_mint.get("mint_authority"),
            "freeze_authority": rpc_mint.get("freeze_authority"),
            "extensions": extensions,
            "error": report.rpc_mint_error,
        },
        "supply_note": report.supply_note,
        "holders": {
            "top10_share_pct": holders.get("top10_share_pct"),
            "total_supply": holders.get("total_supply"),
            "total_supply_source": holders.get("total_supply_source"),
            "top5": (holders.get("top10") or [])[:5],
            "note": holders.get("note"),
            "error": report.holders_error,
        },
        "supply_trend": report.supply_trend or {},
        "supply_breakdown": report.supply_breakdown or {},
        "top_traders": report.top_traders or [],
        "pool_events": report.pool_events or {},
        "comparables": report.comparables or [],
        "comparables_filter": report.comparables_filter,
        "unavailable": report.unavailable or [],
        "sources": report.sources or [],
        "calls": calls,
        "key_active": key_active(),
        "memo_text": memo_text,
        "memo_file": memo_file,
    }


def list_memos():
    """Saved memos, newest first, with score and verdict parsed."""
    out = []
    if not os.path.isdir(MEMO_DIR):
        return out
    for name in sorted(os.listdir(MEMO_DIR), reverse=True):
        if not name.endswith(".md"):
            continue
        path = os.path.join(MEMO_DIR, name)
        try:
            with open(path, "r", encoding="utf-8") as handle:
                text = handle.read(4096)
        except OSError:
            continue
        score = SCORE_RE.search(text)
        verdict = VERDICT_RE.search(text)
        title = TITLE_RE.search(text)
        out.append({
            "file": name,
            "title": title.group(1).strip() if title else name,
            "score": int(score.group(1)) if score else None,
            "verdict": verdict.group(1) if verdict else None,
        })
    return out


def save_memo(report, calls):
    """Same file naming as the CLI: memos/<SYMBOL>-<YYYY-MM-DD>.md."""
    text = render_memo(report, calls)
    if report.symbol:
        symbol = report.symbol.upper().replace("/", "-")
    elif report.input_kind == "address":
        symbol = "mint-" + report.raw_input[:8]
    else:
        symbol = "unknown"
    date = utcnow_iso()[:10]
    os.makedirs(MEMO_DIR, exist_ok=True)
    memo_file = "%s-%s.md" % (symbol, date)
    memo_path = os.path.join(MEMO_DIR, memo_file)
    with open(memo_path, "w", encoding="utf-8") as handle:
        handle.write(text)
    return text, memo_file


def run_check_job(job_id, query):
    """Background worker: run the full pipeline, then save the memo."""
    with JOBS_LOCK:
        job = JOBS[job_id]
    client = CoinGeckoClient()
    rpc = SolanaRpcClient()
    job["client"] = client
    job["rpc"] = rpc
    job["started_at"] = utcnow_iso()
    try:
        report = analyze(client, rpc, query, probe_gated=True)
        calls = {
            "coingecko_made": client.calls_made,
            "coingecko_cached": client.calls_cached,
            "rate_limit_hits": client.rate_limit_hits,
            "rpc_made": rpc.calls_made,
            "rpc_failed": rpc.calls_failed,
        }
        if (
            not report.name
            and not report.coin_id
            and not report.onchain
            and not report.rpc_mint
        ):
            job["status"] = "error"
            job["error"] = (
                "Input %r tidak dapat dikenali sebagai token apa pun. "
                "Coba ticker yang benar (mis. SOL) atau alamat mint "
                "Solana yang lengkap." % query
            )
            return
        memo_text, memo_file = save_memo(report, calls)
        job["result"] = report_to_dict(report, calls, memo_text, memo_file)
        job["status"] = "done"
    except Exception as exc:  # noqa: BLE001 - surfaced to the browser
        job["status"] = "error"
        job["error"] = "Pengecekan gagal: %s" % exc
    finally:
        job["finished_at"] = utcnow_iso()
        job["calls_made"] = client.calls_made
        CHECK_LOCK.release()


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):  # keep the console quiet
        pass

    def _send_json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_html(self, status, body_bytes):
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body_bytes)))
        self.end_headers()
        self.wfile.write(body_bytes)

    def _read_json(self):
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0 or length > 4096:
            return {}
        try:
            return json.loads(self.rfile.read(length).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return {}

    def do_GET(self):  # noqa: N802 - BaseHTTPRequestHandler naming
        parsed = urlparse(self.path)
        path = parsed.path
        if path in ("/", "/index.html"):
            index_path = os.path.join(WEB_DIR, "index.html")
            try:
                with open(index_path, "rb") as handle:
                    self._send_html(200, handle.read())
            except OSError:
                self._send_json(500, {"error": "index.html tidak ditemukan"})
            return
        if path == "/api/health":
            self._send_json(200, {
                "status": "ok",
                "version": __version__,
                "analyst_key": key_active(),
                "memos": len(list_memos()),
                "job_active": CHECK_LOCK.locked(),
            })
            return
        if path == "/api/history":
            self._send_json(200, {"memos": list_memos()})
            return
        if path == "/api/memo":
            query = parse_qs(parsed.query)
            name = (query.get("file") or [""])[0]
            if not MEMO_FILE_RE.match(name):
                self._send_json(400, {"error": "nama file tidak valid"})
                return
            memo_path = os.path.realpath(os.path.join(MEMO_DIR, name))
            if not memo_path.startswith(os.path.realpath(MEMO_DIR)):
                self._send_json(400, {"error": "nama file tidak valid"})
                return
            try:
                with open(memo_path, "r", encoding="utf-8") as handle:
                    text = handle.read()
            except OSError:
                self._send_json(404, {"error": "memo tidak ditemukan"})
                return
            self._send_json(200, {"file": name, "text": text})
            return
        if path.startswith("/api/job/"):
            job_id = path[len("/api/job/"):]
            with JOBS_LOCK:
                job = JOBS.get(job_id)
            if not job:
                self._send_json(404, {"error": "job tidak ditemukan"})
                return
            client = job.get("client")
            payload = {
                "id": job["id"],
                "query": job["query"],
                "status": job["status"],
                "calls_made": (
                    client.calls_made if client is not None
                    else job.get("calls_made", 0)
                ),
                "started_at": job.get("started_at"),
                "finished_at": job.get("finished_at"),
            }
            if job["status"] == "done":
                payload["result"] = job.get("result")
            if job["status"] == "error":
                payload["error"] = job.get("error")
            self._send_json(200, payload)
            return
        self._send_json(404, {"error": "rute tidak dikenal"})

    def do_POST(self):  # noqa: N802 - BaseHTTPRequestHandler naming
        parsed = urlparse(self.path)
        path = parsed.path
        if path == "/api/check":
            data = self._read_json()
            query = str(data.get("query") or "").strip()
            if not query or len(query) > 64:
                self._send_json(400, {
                    "error": "Isi ticker atau alamat mint dulu (maks 64 karakter).",
                })
                return
            if not CHECK_LOCK.acquire(blocking=False):
                self._send_json(409, {
                    "error": "Satu pengecekan sedang berjalan. "
                    "Tunggu sampai selesai.",
                })
                return
            job_id = uuid.uuid4().hex[:12]
            job = {
                "id": job_id,
                "query": query,
                "status": "running",
                "calls_made": 0,
                "started_at": utcnow_iso(),
                "finished_at": None,
                "client": None,
                "rpc": None,
                "result": None,
                "error": None,
            }
            with JOBS_LOCK:
                JOBS[job_id] = job
            thread = threading.Thread(
                target=run_check_job, args=(job_id, query), daemon=True
            )
            thread.start()
            self._send_json(202, {"job_id": job_id, "status": "running"})
            return
        if path == "/api/scout":
            if CHECK_LOCK.locked():
                self._send_json(409, {
                    "error": "Satu pengecekan sedang berjalan. "
                    "Tunggu sampai selesai.",
                })
                return
            data = self._read_json()
            try:
                limit = int(data.get("limit") or 10)
            except (TypeError, ValueError):
                limit = 10
            limit = max(1, min(limit, 20))
            client = CoinGeckoClient()
            result = fetch_new_pools(client, limit=limit)
            if result.get("status") != 200:
                self._send_json(200, {
                    "status": result.get("status"),
                    "pools": [],
                    "error": (
                        "Endpoint new_pools mengembalikan HTTP %s. "
                        "Coba lagi nanti." % result.get("status")
                    ),
                })
                return
            self._send_json(200, {
                "status": 200,
                "pools": result.get("pools") or [],
                "fetched_at_utc": utcnow_iso(),
            })
            return
        self._send_json(404, {"error": "rute tidak dikenal"})


def main():
    parser = argparse.ArgumentParser(
        description="Argus Web UI: paste a ticker or contract address, click Cek.",
    )
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(
        "Argus Web UI %s berjalan di http://%s:%d/ (Ctrl+C untuk berhenti)"
        % (__version__, args.host, args.port)
    )
    print("Kunci Analyst aktif: %s" % ("ya" if key_active() else "tidak"))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nBerhenti.")
        server.shutdown()


if __name__ == "__main__":
    main()
