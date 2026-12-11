# Keyed test: CoinGecko Analyst (Pro) key in Argus

Date: 2026-12-11, runs 03:34-03:38 UTC (10:34-10:38 WIB).
Key source: email from Brian at CoinGecko, 11 Dec 2026 10:14 WIB,
"Your Coingecko API key for the Long Tail hackathon". Analyst plan,
access ends 31 December 2026. Base URL pro-api.coingecko.com/api/v3,
header x-cg-pro-api-key. Key lives only in local `.env` (mode 0600,
gitignored); it is not printed or stored anywhere else in this note.

## Client changes made for this test

- `agent/coingecko.py`: when `COINGECKO_API_KEY` is set, the client
  uses `https://pro-api.coingecko.com/api/v3` with header
  `x-cg-pro-api-key`. Keyless mode is unchanged (public API, no key).
  Keyed pacing stays 1 s between calls.
- `agent/__init__.py`: minimal stdlib `.env` loader at import
  (KEY=VALUE, skips comments/blanks, never overrides real env vars,
  never prints values). This makes the key work for both the CLI
  (`python -m agent`) and the Web UI server (it imports `agent`).
- `.env.example` and README key paragraphs updated to describe the
  Analyst Pro key instead of the old "free demo key" text.

## Keyed endpoint probe (Pro API, 11 Dec 03:36 UTC)

`/ping` 200. 15 calls, 0 rate-limit hits. Previously 401 keyless,
now 200: supply_breakdown, list/new, onchain networks, onchain
dexes, onchain token_price, onchain ohlcv/day, onchain token info,
onchain new_pools. Also 200 when called with the parameters the
agent uses: top_gainers_losers (`?duration=24h`), megafilter
(`?category=...`).

Still failing or odd, with the exact server reason:

- total_supply_chart 401, circulating_supply_chart 401, both with
  error_code 10005: "This endpoint is exclusive to Enterprise plan
  customers only." Supply trend can never work on this Analyst key.
- top_holders 404 in a bare probe (no params) but 200 in the agent
  run; see the holder finding below.
- top_gainers_losers 400 and megafilter 422 in a bare probe (no
  params); both 200 with the agent's parameters.
- top_traders 404 "Not found" for WSOL, 200 for QTC (real data).
- liquidity_events 400 "Liquidity events are not tracked for this
  network or DEX." for both top pools tried.

## Memo results

### SOL: 84 / 100, CAUTION, raw 85, cap 84 still applied

File `memos/SOL-2026-12-11.md`, generated 2026-12-11T03:35:56Z.
Breakdown 30/25/0/15/15. Price $58.05, mcap $34.48B, FDV $37.09B,
24h volume $2.53B, 24h -4.95%, 30d -30.26%. Onchain reserve
$15.67B. 18 CoinGecko calls, 0 rate-limit hits.

### QTC: 60 / 100, CAUTION, raw 70, cap 60 still applied

File `memos/QTC-2026-12-11.md`, generated 2026-12-11T03:38:15Z.
Breakdown 15/25/0/15/15. Price $32.59, mcap $12.79M, FDV
$190.39M, 24h volume $1.17M, 24h +4.48%, 30d -43.88%. Mint
authority LIVE, supply mismatch RPC 49,544 vs CoinGecko 5,841,555
(99% apart). Reserve $560,541. 18 CoinGecko calls, 0 rate-limit
hits.

## What the key unlocked and the memos used

- "Why did it move": top_gainers_losers now returns 200, so the
  "not in today's top 30 gainers or losers" line is data-backed.
- Comparables via megafilter now return 200 with real category
  filters (SOL: BNB/XRP/TRX; QTC: ONE/GALA/PLUME).
- Top traders: real data in the QTC memo (5 traders with realized
  PnL, buys/sells). Still 404 for WSOL.
- Gated probes /info and /pools return 200 (fetched and recorded
  in Sources).

## Decisive finding: holder data unlocked but not consumed

Both memos still score holder concentration 0/15 with "top 10
holder share unknown", so neither verdict changed (SOL 84, QTC 60,
same as the keyless memos).

Reason, verified in code (`agent/analyze.py`): holder share is
computed only from Solana RPC `getTokenLargestAccounts`. The
CoinGecko `/top_holders` gated probe is fetched and stored in
`report.gated`, but its data is never parsed into a share. In both
runs the RPC call failed with HTTP 429 after 3 attempts (the public
Solana RPC rate-limits this VM's IP), so the RPC-only path produced
nothing and the memo fell back to "unknown".

The CoinGecko data itself is complete and usable. Direct read of
`/top_holders` with the key:

- SOL (WSOL): 10 holders, top-10 share 59.74%. Rank 1 is an LP pool
  at 30.08%, rank 10 also LP at 1.52%.
- QTC: 10 holders, top-10 share 72.10%. Rank 1 is an LP pool at
  57.41%.

Projected scores if the agent parses `report.gated["top_holders"]`
percentages as a fallback when the RPC path fails (rubric: top-10
at or below 20% = 15, 40% = 10, 60% = 5, above 60% = 0):

- SOL: 59.74% gives 5 holder points, raw 85 + 5 = 90, cap lifted
  (holders known) => GO 90. First GO memo.
- QTC: 72.10% gives 0 holder points, raw stays 70, and the
  live-mint plus concentrated-holders cap at 60 still applies
  (top-10 above 50%) => CAUTION 60, unchanged. The key confirms
  the concentration honestly instead of leaving it unknown.

Follow-up (done 11 Dec, see "Fix applied" below): parse the gated
top_holders percentages into `report.holders` as the fallback,
then re-run both memos and confirm SOL reaches GO.

## Still unavailable, and why

- Supply trend (30 days): Enterprise-only endpoints, 401 on the
  Analyst key for both coins. The supply-growth-with-live-mint cap
  can never trigger through these endpoints on this key.
- Supply breakdown: endpoint works (200 when probed), but the agent
  skips it because both coins report `has_supply_breakdown` false
  in /coins/{id}. No labeled-wallet note for SOL or QTC.
- Pool liquidity events: 400, not tracked for the top pool's
  network/DEX, for both coins.
- Holder concentration via RPC: public Solana RPC 429 in both runs
  (getTokenLargestAccounts, 3 attempts each). Independent of the
  CoinGecko key.

## Memo text staleness noticed (fixed 11 Dec, see below)

- The "Call budget" footer still prints keyless pacing ("max 4
  CoinGecko calls per minute, 15 s between calls") on keyed runs;
  the Sources timestamps show calls about 2 s apart (1 s pacing).
- The Holder and Onchain-liquidity sections still say "tidak
  tersedia via public API tanpa kunci" even though the endpoints
  returned HTTP 200 in the run. The wording predates the key and
  now misdescribes the state: the data was fetched, it is just not
  parsed into the score.

## Fix applied 11 Dec: holder fallback from gated /top_holders

`agent/analyze.py` gained `_holders_from_gated_top_holders(report)`:
when the Solana RPC `getTokenLargestAccounts` call fails (HTTP 429
in both runs here) or returns nothing, the agent parses the
`report.gated["top_holders"]` percentages (CoinGecko onchain
endpoint, 10 holders with a ready-made `percentage` each) into
`report.holders`. Response shape verified live before writing the
parser: `data.attributes.holders[]` with `rank`, `address`,
`label`, `amount`, `percentage`, `value`. The RPC path stays
primary; the fallback runs only at the three early-return points
of `fetch_solana_rpc` (RPC exception, empty list, no usable total
supply). The memo now records the real source
(`report.holders["source"]`) instead of hardcoding the RPC, and
the "CoinGecko top holders: tidak tersedia" line is only printed
when the gated data was not used. `agent/scoring.py`
`score_holders` docstring and the `probe_gated_onchain` docstring
updated from "demo key" to the Analyst Pro key.

Memo staleness fixed in the same pass: the "Call budget" footer
now prints 1 s pacing when the run was keyed (`calls["keyed"]`,
set in `agent/__main__.py` and `web/server.py`).

Re-runs after the fix (same day, keyed):

### SOL: 90 / 100, GO, raw 90 (first GO memo)

File `memos/SOL-2026-12-11.md`, regenerated after the fix.
Breakdown 30/25/5/15/15. Top 10 holders 59.7% from CoinGecko
top_holders (rank 1 LP 30.08%), 5 holder points, both caps lifted
(holders known). 18 CoinGecko calls, 0 rate-limit hits.

### QTC: 60 / 100, CAUTION, raw 70, unchanged

File `memos/QTC-2026-12-11.md`, regenerated after the fix.
Breakdown 15/25/0/15/15. Top 10 holders 72.1% from CoinGecko
top_holders (rank 1 LP 57.41%), 0 holder points, live-mint plus
concentrated-holders cap at 60 still applies. 18 CoinGecko
calls, 0 rate-limit hits.
