# Argus Web UI

One web page for Argus: paste a ticker or contract address (CA),
click Check, and the due-diligence memo appears. No terminal, no private
key, no seed phrase.

## Running it

From the repo root:

```
python web/server.py
```

Then open http://127.0.0.1:8080/ in a browser.

Options:

```
python web/server.py --host 127.0.0.1 --port 8080
```

The server uses Python stdlib only (http.server). No new dependencies:
requirements stay stdlib + requests.

## How to use

1. Type a ticker (e.g. SOL) or paste a Solana mint address into the
   large field, then click **Check**. Or press Enter.
2. The check runs in the background and the page shows progress
   (CoinGecko call count + elapsed time). Without an Analyst key, one
   memo takes about 3-5 minutes under the public API rate limit
   (max 4 calls per minute, 15 seconds between calls).
3. Results appear on the page: token card (price, market cap, FDV, 24h
   volume), 0-100 score gauge + GO / CAUTION / BLOCK verdict, five
   check cards (mint authority, freeze authority, liquidity, holders,
   market), 7-day volatility, why it moved, liquidity and venues,
   Solana mint checks, holder concentration, comparable tokens, the
   list of unavailable data with reasons, the full memo, and the source
   of every number.
4. Click **Scout new pools** to see the newest Solana pools from
   CoinGecko new_pools. Each pool has a **Check this token** button
   that fills the input with its mint address.
5. History at the bottom shows the memos already made (read from
   memos/). Click one to read it.

## API endpoints

- `GET /` : main page.
- `GET /api/health` : server status, version, Analyst key status,
  saved memo count, and whether a job is running.
- `POST /api/check` : JSON body `{"query": "SOL"}`. Returns
  `{"job_id": "...", "status": "running"}`. One check runs at a time;
  a second request gets HTTP 409.
- `GET /api/job/<id>` : job status (`running`, `done`, `error`),
  call count, and the full result when done.
- `POST /api/scout` : newest Solana pools, one CoinGecko call.
- `GET /api/history` : saved memos with score and verdict.
- `GET /api/memo?file=NAME.md` : contents of one saved memo. File
  names are validated strictly (only .md files inside memos/).

## Design (v2)

Premium dark theme: near-black background #0B0D0E, panels #121518 /
#171B1E, hairline borders, one gold accent #D8A24A, verdict colors
only where they mean something (GO #34D399, CAUTION #FBBF24,
BLOCK #F87171). Small-caps section labels, tabular figures, generous
spacing. No external dependencies, no web fonts. All UI text is
English and free of em dashes.

## Data honesty

This UI shows the same data as the CLI agent, from the same functions
in agent/ (no duplicated check or memo logic). Data that is unavailable
is written "Unavailable" with its reason, never invented. Every number
shows its source (CoinGecko or Solana RPC). Analyst key status is shown
in the header and in results: without a key, holder concentration and
locked onchain endpoints stay unavailable, and scores are capped at 84
(no GO).

## Security

- Input is only a ticker or a public mint address. The UI never asks
  for a private key, seed phrase, or any credential.
- No secret is stored or committed. An API key (if any) is only read
  from the environment COINGECKO_API_KEY, like the CLI agent.
- The /api/memo endpoint rejects path traversal: the file name must
  match the .md name pattern and stay inside memos/.
