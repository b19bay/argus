# Argus

**The hundred-eyed watcher of Solana tokens.**

The name comes from Argus Panoptes, the hundred-eyed giant of Greek myth who never slept and saw everything. It stands for what the CoinGecko API does for this agent: a tireless eye on the live market, turning raw numbers into checkable truth.

A small CLI agent that writes a due-diligence memo for any Solana token
from live public data. No API key needed. Built for the Superteam Earn x
CoinGecko hackathon, track "Long Tail: AI Agents with Coingecko Data".

Give it a ticker, a CoinGecko id, or a Solana mint address. It resolves
the token, pulls market data, price history, trading venues,
volatility, and comparables from the CoinGecko public API, checks the
mint on Solana RPC (mint authority, freeze authority, supply,
largest holders), answers "why did it move" from category and market
context, scores what it found, and prints a memo with a GO / CAUTION /
BLOCK verdict. Every number cites its source endpoint and fetch time.
Anything it could not fetch is written out as unavailable with the
reason, never invented. A scout mode (`--scout-new`) lists the newest
Solana pools. Full endpoint inventory: `API-MAXIMIZATION.md`.

Data provided by CoinGecko.

## Quick start (from a clean clone)

```bash
git clone <this repo>
cd argus
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m agent SOL
```

No key, no account, no `.env` file. The agent runs entirely on the
CoinGecko public API (keyless) and the Solana public RPC. An optional
`COINGECKO_API_KEY` env var (Analyst plan Pro key, e.g. the hackathon
key emailed after registering at the CoinGecko x Superteam form)
switches the client to the Pro API (`pro-api.coingecko.com`) and
unlocks the gated endpoints; see `.env.example`. Never commit a real key.

## Web UI

No terminal? Run:

```bash
python web/server.py
```

Then open http://127.0.0.1:8080/. Paste a ticker or contract address,
click Check, and the memo appears on the page. Full details in web/README.md.

## Examples

```bash
python -m agent SOL
python -m agent jupiter
python -m agent Bn9oW3GVKQdgNJG5w5P53dbuZfUtAehwFAniZYry68T8
python -m agent --scout-new
```

The memo prints to stdout and is saved to `memos/<SYMBOL>-<YYYY-MM-DD>.md`.

Short excerpt from a real run (`python -m agent SOL`, 8 Dec 2026, 10:33 WIB):

```text
# Due Diligence Memo: Solana (SOL)

## DECISION: CAUTION - usable but with a named risk in the notes below

Score: 70 / 100 (raw 70). Bands: 85-100 GO, 55-84 CAUTION, below 55 BLOCK.

## Score breakdown

### Authorities (mint + freeze): 30 / 30
- mint authority renounced (null): supply cannot grow
- freeze authority renounced (null): holders cannot be frozen

### Liquidity / exit: 10 / 25
- no onchain reserve data, exit only via listed venues

| Price | $59.37 | CoinGecko /coins/{id} |
| Market cap | $35.25B | CoinGecko /coins/{id} |
| FDV | $37.92B | CoinGecko /coins/{id} |
| Volume 24h | $4.02B | CoinGecko /coins/{id} |
| Price change 30d | -33.48% | CoinGecko /coins/{id} market_chart |
```

Full memos from the test runs live in `memos/`: SOL (CAUTION 70),
Quantus QTC (CAUTION 55, live mint authority found), Jupiter JUP
(CAUTION 70). Screenshots of real terminal output are in
`docs/screenshots/`:

![SOL memo, real terminal output](docs/screenshots/screenshot-sol-memo.png)

![Quantus memo, real terminal output](docs/screenshots/screenshot-qtc-memo.png)

## How CoinGecko API is used

Base URL keyless: `https://api.coingecko.com/api/v3`, no key. With
`COINGECKO_API_KEY` set (Analyst plan Pro key), the client switches
to `https://pro-api.coingecko.com/api/v3` with header
`x-cg-pro-api-key`, which unlocks the endpoints that returned 401
keyless. Every endpoint below was verified against
docs.coingecko.com and live from this VM on 8 Dec 2026. Full results in `evidence/endpoint-verification.md`
and `evidence/probe-2026-12-08.jsonl`; full inventory (every
endpoint, plan, live status, and why the unused ones stay unused) in
`API-MAXIMIZATION.md`.

| Endpoint | Used for | Keyless status |
| --- | --- | --- |
| `GET /ping` | health check | 200 |
| `GET /search` | resolve ticker or name to a coin id | 200 |
| `GET /coins/{id}` | price, market cap, FDV, volume, supplies, categories, links, Solana mint address | 200 |
| `GET /coins/solana/contract/{address}` | coin by mint address (address input), incl. embedded tickers | 200 |
| `GET /coins/{id}/market_chart?days=30` | 7 and 30 day price changes, highs, lows | 200 |
| `GET /coins/{id}/ohlc?days=7` | volatility: biggest true daily move and widest daily range (4h candles grouped into UTC days), 7 day range position | 200 |
| `GET /coins/{id}/tickers?depth=true` | trading venues, trust scores, spreads, cost to move 2% | 200 |
| `GET /coins/markets?category=solana-ecosystem` | comparable tokens (fallback) | 200 |
| `GET /coins/megafilter` | comparables in the token's own category + market-cap band | 401, needs a key (fallback to /coins/markets) |
| `GET /coins/categories` | category 24h change + volume (why did it move) | 200 |
| `GET /global` | whole-market 24h change, BTC dominance, fear and greed | 200 |
| `GET /search/trending` | is the token trending in search | 200 |
| `GET /coins/top_gainers_losers` | is the token in today's top 30 movers | 401, needs a key (attempted, recorded) |
| `GET /coins/{id}/supply_breakdown` | labeled non-circulating wallets | 401 keyless; 200 with the Analyst key |
| `GET /coins/{id}/total_supply_chart?days=30` | total supply trend (minting evidence) | 401 keyless; 401 with the Analyst key too (Enterprise-only, error 10005) |
| `GET /coins/{id}/circulating_supply_chart?days=30` | circulating supply trend | 401 keyless; 401 with the Analyst key too (Enterprise-only, error 10005) |
| `GET /coins/list?include_platform=true` | fallback: mint address to coin id | 200 |
| `GET /onchain/networks/solana/tokens/{address}` | onchain price, FDV, reserve, volume | 200 at 03:01 UTC, then 401 from 03:14 UTC onward |
| `GET /onchain/.../tokens/{address}/info` | Token Info, GT scores, mint/freeze authority | 401 keyless; 200 with the Analyst key |
| `GET /onchain/.../tokens/{address}/top_holders` | holder distribution | 401 keyless; 200 with the Analyst key (holder fallback source) |
| `GET /onchain/.../tokens/{address}/pools` | top pools per token | 401 keyless; 200 with the Analyst key |
| `GET /onchain/.../tokens/{address}/ohlcv/day` | DEX price history for unlisted tokens | 401 keyless; 200 with the Analyst key |
| `GET /onchain/.../tokens/{address}/top_traders` | top traders by realized PnL | 401 keyless; 200 with the Analyst key (QTC), 404 for WSOL |
| `GET /onchain/.../pools/{pool}/liquidity_events` | liquidity add/remove on the top pool | 401 keyless; 400 with the Analyst key (not tracked for this network/DEX) |
| `GET /onchain/networks/solana/new_pools` | newest Solana pools (`--scout-new`) | 200 |
| `GET /onchain/networks/solana/pools/{address}` | pool reserve | 401, needs a key |
| `GET /onchain/.../pools/{pool}/ohlcv/{timeframe}` | pool OHLCV | 401, needs a key |
| `GET /onchain/networks/solana/trending_pools` | trending pools | 401, needs a key |
| `GET /onchain/search/pools` | pool search | 401, needs a key |
| `GET /onchain/categories/{id}/pools` | not used | Analyst plan and above only |

Full fidelity audit (every agent function mapped to its source endpoint, 9 Dec 2026): `API-FIDELITY.md`. New fields from `/coins/{id}` (no extra calls): ATL + ATH date, 1h change, 24h high/low, market cap rank, community sentiment votes, extended links (telegram, subreddit, GitHub, explorer, whitepaper).

The 401s are endpoint policy, not a bug in this agent. The docs list
those endpoints under "Demo / Keyless API", but live they answer
`Requests without API key are not allowed for this endpoint`. The agent
attempts the three most useful gated endpoints on every run
(`/info`, `/top_holders`, `/pools`) and records the status in the memo.
The Analyst (Pro) key arrived 11 Dec 2026: the client switches to
`pro-api.coingecko.com` when `COINGECKO_API_KEY` is set, the gated
endpoints return 200, and `/top_holders` now feeds the holder score
when the RPC call fails (see "How Solana is used"). The two supply
chart endpoints stay 401 even with the key: they are Enterprise-only.
Keyed results, 11 Dec 2026: `evidence/keyed-test-2026-12-11.md`.
The newer key-only endpoints (supply charts, supply breakdown, top
traders, pool events, token OHLCV) are NOT attempted keyless: they
were verified 401 on 8 Dec 2026, so re-probing them on every keyless
run would burn the shared per-minute budget for a known answer.
Pass `--no-gated-probe` to skip the three attempted probes.

One more surprise from live testing: the base onchain token endpoint
returned 200 twice in the morning and 401 ever since. Keyless onchain
access looks quota-gated per shared IP, not simply open or closed.
The agent treats a 401 there as missing data, falls back to
`/coins/list`, and keeps going. It never crashes a memo over a 401.

### Rate limits (keyless)

The public API allows about 5 calls per minute per shared IP. The
agent never exceeds 4 calls per minute: it sleeps 15 seconds between
calls, honours `Retry-After` on HTTP 429 (waits 60 seconds, retries
once), and caches every response for the run. Typical memo: 15
CoinGecko calls over about 3.5 minutes keyless (13 on the address
path), 0 rate limit hits in all test runs. With `COINGECKO_API_KEY`
set, the interval drops to 1 second (Analyst plan: 500 calls per
minute; the client stays well under that) and the key-only supply
calls are added (about 16-17 calls total).

## How Solana is used

Public RPC: `https://api.mainnet-beta.solana.com`, no key. This is the
independent second source for the security flags, next to CoinGecko.

- `getAccountInfo` on the mint (jsonParsed): program id (classic SPL
  vs Token-2022), decimals, supply, mint authority, freeze authority,
  and Token-2022 extensions when present. A live freeze authority is
  the Solana honeypot: the authority can freeze any holder's token
  account, which blocks selling wallet by wallet.
- `getTokenLargestAccounts` on the mint: top 10 holder share against
  total supply. Pool vaults are NOT stripped, because the per-pool
  endpoint is key-gated, so the share is an upper bound and the memo
  says so. When the RPC call fails, the share comes from CoinGecko
  `/top_holders` percentages instead (same upper-bound caveat: rank 1
  is usually an LP pool).

Two live quirks, both recorded in the memos and in `evidence/`:

- `getTokenLargestAccounts` is heavily rate limited on the public RPC
  from this VM: HTTP 429 or dropped connections on every attempt in
  all test runs. The agent retries 3 times with growing gaps, then
  falls back to the CoinGecko `/top_holders` percentages when a key
  is set. Without a key it still marks holder concentration unknown,
  and holder data therefore caps the score at 84 (no GO without it).
  With the Analyst key (11 Dec 2026) SOL has a holder share (59.7%)
  and its first GO memo (90).
- `getAccountInfo` on the Wrapped SOL mint reports supply `0`, while
  the same call on the USDC mint reports the correct supply. The agent
  notes the quirk and uses CoinGecko supply as the denominator when
  the RPC supply is 0. It also flags a supply mismatch when the RPC
  supply and the CoinGecko total supply disagree by more than 5%.
  Quantus tripped that flag in testing (RPC 48,868 tokens vs
  CoinGecko 5,836,329, 99% apart).

## Scoring rules

The rubric adapts the four gates of the token-due-diligence skill
(exit, supply ownership, liquidity safety, privilege inventory) and
the Solana annex (mint/freeze authority, Token-2022 extensions, LP
depth bands) to API data. Only probed evidence scores; anything
unknown scores 0 and is marked unknown, never assumed safe.

| Area | Max | How points are earned |
| --- | --- | --- |
| Authorities | 30 | mint authority null 15, freeze authority null 15 |
| Liquidity / exit | 25 | reserve above $250K 25, $10K-250K 18, $1K-10K 8, below $1K 0; no reserve data but listed on 3+ venues with median spread at or below 1% 15, otherwise listed venues 10 |
| Holder concentration | 15 | top 10 at or below 20% 15, 40% 10, 60% 5, above 60% 0 |
| Market activity | 15 | 24h volume above $1M 8, $100K 5, $10K 2; 30 day chart present 4; FDV present 3 |
| Transparency | 15 | CoinGecko listing 8, homepage or community links 4, categories 3. Community links now include telegram, subreddit, GitHub, block explorer, and whitepaper from `/coins/{id}` (fidelity audit 9 Dec 2026). |

Hard caps (lowest binding cap wins, caps never add up):

- Live freeze authority: cap 40.
- No observable exit: cap 40.
- Thin liquidity (reserve below $10K): cap 55.
- Live mint authority plus concentrated or unknown holders: cap 60.
- Total supply grew more than 5% in 30 days with live mint authority: cap 55 (needs a key, from total_supply_chart).
- Unknown holder concentration: cap 84.

Verdict bands: 85-100 GO, 55-84 CAUTION, below 55 BLOCK. A verdict
is research, not a recommendation. The memo says so twice.

## Repo layout

```text
agent/            CLI + pipeline (coingecko.py, solana_rpc.py, analyze.py,
                  scoring.py, memo.py, __main__.py)
API-MAXIMIZATION.md  full CoinGecko endpoint inventory (8 Dec 2026)
probe.py          keyless endpoint probe (22 endpoints, 15 s pacing)
memos/            saved memos from the test runs
evidence/         endpoint verification + test run logs + raw stdout
docs/screenshots/ terminal screenshots rendered from real output
requirements.txt  requests only (stdlib + requests, nothing heavy)
.env.example      placeholders only, no real values
LICENSE           MIT
```

## Known limitations

- Holder concentration is usually unknown keyless: CoinGecko
  `top_holders` needs a key and the public RPC rate limits
  `getTokenLargestAccounts`. With the Analyst key (11 Dec 2026) the
  keyed memos have a holder share (SOL 59.7% top 10, GO 90; QTC
  72.1%, CAUTION 60), while keyless runs still cap at 84.
- Per-pool liquidity is unavailable keyless: only the aggregate
  `total_reserve_in_usd` from the base token endpoint, and that
  endpoint itself flipped to 401 during testing. The venues data
  from `/coins/{id}/tickers` softens this: a token on 3+ venues with
  a tight spread now scores 15 instead of 10 for liquidity.
- Two context endpoints are 401 keyless: `/coins/megafilter`
  (comparables fall back to `/coins/markets` in the same size
  category) and `/coins/top_gainers_losers` (that line of the
  why-did-it-move section is unavailable until a key is set).
- Supply trend, supply breakdown, top traders, and pool liquidity
  events all need a key. They are implemented and wired, but the
  keyless runs skip them and say so in the memo.
- `GET /global/market_cap_chart` is 401 keyless (verified 9 Dec 2026).
  `new_pools` and the onchain token endpoint are quota-gated per shared
  IP and can flip to 401 between runs; scout mode and memos already
  handle that as unavailable.
- Name resolution is search-first on purpose: a bare id can belong to
  a different small project (`jupiter` is Jupiter Project, not the
  Jupiter Exchange token). The agent picks the biggest symbol match
  or the first search result instead. Pass an exact mint address when
  precision matters.
- Prices are point-in-time. A memo is a snapshot, not a live feed.

## Disclaimer

This memo is automated research for a hackathon demo. It is not
financial advice, not an offer to buy or sell, and the score is only
as good as the public data it could fetch. Verify everything
independently before any decision.

Data provided by CoinGecko.

## License

MIT. See `LICENSE`.
