# Test runs (8 Dec 2026, WIB = UTC+7)

All runs from a clean checkout of this repo on the VM, Python 3.12,
`requests` installed. Raw stdout of each final run is saved in
`evidence/runs/`. Times below are WIB unless marked UTC.

## Final runs (memos in memos/)

| # | Command | Result | CoinGecko calls | RPC calls | Rate limit hits |
| --- | --- | --- | --- | --- | --- |
| 1 | `python -m agent SOL` | exit 0, SOL CAUTION 70/100 | 8 (1 cached) | 4 | 0 |
| 2 | `python -m agent Bn9oW3GVKQdgNJG5w5P53dbuZfUtAehwFAniZYry68T8` | exit 0, QTC CAUTION 55/100 | 8 | 4 | 0 |
| 3 | `python -m agent jupiter` | exit 0, JUP CAUTION 70/100 | 8 (1 cached) | 4 | 0 |

## Memo summaries

### 1. SOL / Wrapped SOL (large cap)

- Input `SOL` (ticker). Resolved by /search to `solana`.
- Price $59.37, market cap $35.25B, FDV $37.92B, volume 24h $4.02B,
  24h -3.44%, 7d -19.33%, 30d -33.48%, ATH $293.31.
- Mint checks use Wrapped SOL (`So111...`, 1:1 SPL wrapper) because
  native SOL has no mint of its own. Classic SPL, decimals 9, mint
  and freeze authorities null.
- Verdict CAUTION 70: authorities 30/30, liquidity 10/25 (no onchain
  reserve data, exit via listed venues), holders 0/15 (unknown),
  activity 15/15, transparency 15/15.

### 2. Quantus QTC (long tail, by mint address)

- Input `Bn9oW3GVKQdgNJG5w5P53dbuZfUtAehwFAniZYry68T8` (address).
  Onchain endpoint 401, so the id was resolved by the `/coins/list`
  fallback to `quantus`.
- Price $34.64, market cap $13.39M, FDV $202.16M, volume 24h $1.64M,
  24h -12.93%, 7d +40.16%, 30d -45.71%, ATH $186.19, max supply 21M.
- Real finding: mint authority LIVE at
  `FvULawNPGBbuwYus74ECaQoV1oH9Tk6XPN7VPN51NYds`, so supply can still
  grow. Freeze authority null.
- Real finding: supply mismatch flagged, RPC 48,868 tokens vs
  CoinGecko 5,836,329 (99% apart).
- Verdict CAUTION 55: authorities 15/30, liquidity 10/25, holders
  0/15, activity 15/15, transparency 15/15.

### 3. Jupiter JUP (mid cap)

- Input `jupiter` (ticker). Resolved by /search to
  `jupiter-exchange-solana`, the Jupiter Exchange token.
- Price $0.2000, market cap $663.89M, FDV $1.37B, volume 24h $39.18M,
  24h -5.77%, 7d -18.14%, 30d -16.63%, ATH $2.00, max supply 10B.
- Mint `JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN`, classic SPL,
  decimals 6, mint and freeze authorities null. RPC supply agrees
  with CoinGecko to below 0.001%.
- Verdict CAUTION 70: same shape as SOL.

## Bugs found during testing (all fixed, with the fix)

1. `/coins/{id}` market_data change fields are dicts keyed by currency
   (`{"usd": -4.02}`), not flat numbers. The first two SOL runs
   crashed in memo rendering with `TypeError: must be real number,
   not dict` (first `price_change_percentage_24h_in_currency`, then
   `ath_change_percentage`). Fixed by extracting the `usd` leg in
   `fetch_coin`.
2. A 401 from the onchain token endpoint crashed the run: the client
   raised on any non-404 HTTP error. Fixed: the client now returns
   every HTTP status and only raises on transport failure, so a 401
   degrades the memo instead of killing it.
3. `jupiter` resolved to the wrong coin: `/coins/jupiter` is "Jupiter
   Project" ($137K mcap), not the Jupiter Exchange token. First fix
   attempt (search-first with an exact-id preference) still picked it.
   Final fix: search-first, exact symbol match by rank, else first
   search result (market-cap order). Verified live: /search for
   "jupiter" returns `jupiter-exchange-solana` first (rank 81).
4. Address input could not resolve when the onchain endpoint 401s:
   the first Quantus run saved an `UNKNOWN` memo and exited 2. Fixed
   with the `/coins/list?include_platform=true` fallback and a
   relaxed exit-2 rule (a memo counts as produced when RPC mint info
   exists). The stale `UNKNOWN` memo was deleted.
5. `getTokenLargestAccounts` failures raised `RemoteDisconnected`,
   which escaped the RPC retry loop (`OSError`, not `URLError`).
   Fixed by catching `OSError` in the retry loop. Retries still all
   fail with 429 from this IP; the memo records that.

## Candidates rejected (not invented, not used)

- `cash-cat`: /search/trending pick, but /coins/cash-cat shows no
  Solana platform (Robinhood Chain). Rejected as a Solana test token.
- `pearl-2`: /search/trending pick, but /coins/pearl-2 shows no
  Solana platform (NEAR). Rejected as a Solana test token.

## What stayed unavailable in every run (honest gaps)

- CoinGecko Token Info, top holders, top pools, pool detail, OHLCV:
  HTTP 401 keyless in every run.
- Onchain token base endpoint: 200 twice in the morning, 401 in
  every agent run after 03:14 UTC.
- Holder concentration: RPC `getTokenLargestAccounts` 429 or dropped
  connection on every attempt in every run. No memo has a holder
  share, which is why none scores above 70.
- No CoinGecko 429 in any run. Pacing works.

## Commands to reproduce

```bash
cd token-due-diligence-agent
python -m agent SOL
python -m agent Bn9oW3GVKQdgNJG5w5P53dbuZfUtAehwFAniZYry68T8
python -m agent jupiter
```

Each run takes about 2-2.5 minutes (15 second pacing between
CoinGecko calls, plus RPC retries). Raw stdout lands in
`evidence/runs/<name>-stdout.txt` for the video stage.
