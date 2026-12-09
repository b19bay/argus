# Endpoint verification (live, 8 Dec 2026, from this VM)

Method: each endpoint was called keyless (no header, no key) from the
VM over the egress proxy, with 13-16 seconds between calls. Docs
source: docs.coingecko.com, "Endpoint Overview" (Demo / Keyless API
list) plus the per-endpoint reference pages for `/coins/markets`,
`/coins/{id}/market_chart`, `/search`, and
`/onchain/networks/{network}/tokens/{address}/info`. Solana RPC calls
went to `https://api.mainnet-beta.solana.com`.

## CoinGecko: works keyless

| Endpoint | First seen | Status | Notes |
| --- | --- | --- | --- |
| `GET /api/v3/ping` | 03:01 UTC | 200 | `{"gecko_says":"(V3) To the Moon!"}` |
| `GET /search?query=solana` | 03:01 UTC | 200 | coins sorted by market cap |
| `GET /search?query=jupiter` | 03:25 UTC | 200 | first result `jupiter-exchange-solana`, rank 81; id `jupiter` is Jupiter Project, rank 4884 |
| `GET /search/trending` | 03:03 UTC | 200 | `cash-cat`, `bitcoin`, `starknet`, `pearl-2`, `quantus` ... |
| `GET /coins/markets?vs_currency=usd&ids=solana` | 03:01 UTC | 200 | SOL $59.18 at the time |
| `GET /coins/markets?category=solana-ecosystem` | 03:02 UTC | 200 | category exists; list is tag-based and includes multichain coins (USDT, USDC, LINK, WBTC) so the agent filters stablecoins out |
| `GET /coins/solana` | 03:01 UTC | 200 | full market_data, categories, links, platforms |
| `GET /coins/quantus` | 03:05 UTC | 200 | platforms.solana `Bn9oW3GVKQdgNJG5w5P53dbuZfUtAehwFAniZYry68T8` |
| `GET /coins/cash-cat` | 03:05 UTC | 200 | NOT Solana (Robinhood Chain); rejected as a test token |
| `GET /coins/pearl-2` | 03:05 UTC | 200 | NOT Solana (NEAR); rejected as a test token |
| `GET /coins/jupiter-exchange-solana` | 03:26 UTC | 200 | Jupiter Exchange token; platforms.solana `JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN` |
| `GET /coins/solana/market_chart?days=7` | 03:01 UTC | 200 | 169 points |
| `GET /coins/solana/market_chart?days=30` | 03:17 UTC | 200 | 721 points |
| `GET /coins/categories/list` | 03:03 UTC | 200 | `solana-ecosystem`, `solana-meme-coins` |
| `GET /coins/list?include_platform=true` | 03:21 UTC | 200 | large list; used as the mint-to-id fallback |

## CoinGecko onchain: key-gated in practice

Every onchain endpoint below returns HTTP 401 keyless with the body
`{"error_code":401,"error_message":"Requests without API key are not
allowed for this endpoint. Sign up for an API plan at:
https://www.coingecko.com/en/api/pricing."}`. The docs list them
under "Demo / Keyless API", but live they need at least a free demo
key. The agent attempts the three most useful ones per run and records
the 401; with `COINGECKO_API_KEY` set they return real data.

| Endpoint | Seen | Status |
| --- | --- | --- |
| `GET /onchain/networks/solana/tokens/{address}/info` | 03:01, 03:17, 03:22, 03:27 UTC | 401 every time |
| `GET /onchain/networks/solana/tokens/{address}/top_holders` | 03:02, 03:18, 03:22, 03:27 UTC | 401 every time |
| `GET /onchain/networks/solana/tokens/{address}/holders_chart` | 03:03 UTC | 401 |
| `GET /onchain/networks/solana/tokens/{address}/pools` | 03:01, 03:18, 03:22, 03:27 UTC | 401 every time |
| `GET /onchain/networks/solana/pools/{address}` | 03:05 UTC | 401 (pool `Czfq3xZZDmsdGdUyrNLtRhGc47cXcZtLG4crryfu44zE`, Orca WSOL pool, address from DexScreener test setup only) |
| `GET /onchain/networks/solana/pools/{pool}/ohlcv/day` | 03:05 UTC | 401 |
| `GET /onchain/networks/solana/pools` | 03:04 UTC | 401 |
| `GET /onchain/networks/solana/trending_pools` | 03:01 UTC | 401 |
| `GET /onchain/search/pools?query=SOL` | 03:04 UTC | 401 |
| `GET /onchain/networks/solana/tokens/{address}?include=top_pools` | 03:04 UTC | 401 (the include parameter itself triggers the gate) |

## CoinGecko onchain base token endpoint: flipped during testing

`GET /onchain/networks/solana/tokens/{address}` (no include param)
returned HTTP 200 twice:

- 03:01 UTC, Wrapped SOL: price_usd 59.1079, fdv_usd 816,517,902,
  market_cap_usd 816,457,444, total_reserve_in_usd ~16.04B,
  volume h24 $2.256B, coingecko_coin_id `wrapped-solana`.
- 03:02 UTC, same call repeated: 200 again.

Then from 03:14 UTC onward it returns HTTP 401 with the same
key-required message, on every call, with default and agent
User-Agents alike (re-tested 03:15 UTC). `/ping` still returns 200
from the same IP, so this is per-endpoint gating, not a dead API.

Likely cause: keyless onchain access is quota-gated per shared IP,
not simply open or closed. The agent treats a 401 here as missing
data, falls back to `/coins/list` for the mint-to-id lookup, and
keeps going. A demo key would restore it.

Not used, per the research plan: `/onchain/categories/{category_id}/pools`
(Analyst plan and above only).

## Solana public RPC

| Method | Seen | Result |
| --- | --- | --- |
| `getAccountInfo` (WSOL mint, jsonParsed) | 03:01, 03:05, 03:15 UTC | 200. decimals 9, mintAuthority null, freezeAuthority null, supply `0` (see quirk below) |
| `getAccountInfo` (USDC mint, control) | 03:24 UTC | 200. decimals 6, supply `8633208936927061`, mintAuthority `BJE5MMbqXjVwjAF7oxwPYXnTXDyspzZyt4vwenNw5ruG`, freezeAuthority `7dGbd2QZcCKcTndnHcTL8q7SMVXAkp688NTQYwrRCrar` |
| `getAccountInfo` (QTC mint) | 03:20, 03:23 UTC | 200. decimals 9, supply `48867585098988`, mintAuthority `FvULawNPGBbuwYus74ECaQoV1oH9Tk6XPN7VPN51NYds`, freezeAuthority null |
| `getAccountInfo` (JUP mint) | 03:28 UTC | 200. decimals 6, supply `6861485377841291`, mintAuthority null, freezeAuthority null |
| `getTokenLargestAccounts` (any mint) | 03:02-03:28 UTC | 429 `Too many requests for a specific RPC call`, HTTP 000 (connection failed), or `Remote end closed connection without response`, on every attempt in every run, after 3 retries with 10s/20s gaps |

## Quirks recorded

1. WSOL supply reads `0` from the public RPC on repeated calls, while
   the USDC control call reads the correct supply. The agent notes
   this in the memo and uses CoinGecko supply as the denominator.
2. Quantus supply mismatch: RPC supply 48,868 tokens vs CoinGecko
   total supply 5,836,329 (99% apart). Flagged in the QTC memo.
3. Jupiter supply agrees: RPC 6,861,485,378 vs CoinGecko 6,861,485,465
   (below 0.001% apart, no flag).
4. No CoinGecko 429 was hit in any run (rate limit hits: 0 everywhere).
   All 429s came from the Solana public RPC method
   `getTokenLargestAccounts`.

## Rate limit evidence

Keyless CoinGecko: about 5 calls per minute per shared IP (research
finding, independent test 26 Nov 2026: 6th call in a minute got HTTP
429 with Retry-After 60). The agent paces at 15 seconds between
calls (max 4 per minute) and honours Retry-After. No 429 was observed
in the test runs below.

## Probe 8 Dec 2026, second round (22 endpoints, API maximization)

Full results: `probe-2026-12-08.jsonl` (one JSON line per endpoint)
and the complete inventory in `API-MAXIMIZATION.md`. Method: same
keyless client, 15 s pacing, no key. Summary (12:30-13:00 WIB run,
about 05:30-06:00 UTC):

200 keyless: /coins/{id}/tickers, /coins/{id}/ohlc (7d, 42 candles),
/coins/solana/contract/{mint}, /coins/categories, /global,
/coins/{id}/history, /simple/price, /simple/token_price/solana,
/search/trending, /onchain/networks/solana/new_pools (20 pools).

401 keyless (needs a key): /coins/{id}/supply_breakdown,
/coins/{id}/total_supply_chart, /coins/{id}/circulating_supply_chart,
/coins/top_gainers_losers, /coins/list/new, /coins/megafilter,
/onchain/networks, /onchain/networks/solana/dexes,
/onchain/simple/networks/solana/token_price/{address},
/onchain/networks/solana/tokens/multi,
/onchain/networks/solana/tokens/{address}/ohlcv/day,
/onchain/networks/solana/tokens/{address}/top_traders.

Surprises vs the docs "Demo / Keyless API" listing: megafilter,
top_gainers_losers, list/new, and both supply charts are 401
keyless even though the docs list them as keyless. The one onchain
endpoint that IS open keyless is new_pools (200 with 20 pools).
The base onchain token endpoint stayed 401 in this round.
