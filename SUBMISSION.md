# Submission: Argus — Superteam x CoinGecko Hackathon

Track: Long Tail: AI Agents with Coingecko Data
Project: Argus — the hundred-eyed watcher of Solana tokens
Version: argus 0.1.0
Repo: https://github.com/b19bay/argus (public)
Demo video: https://drive.google.com/file/d/18_g3Fg6VJBGbmz8GpG20GcaG3IGxQzUt/view?usp=drivesdk
(177.7 seconds, 1280x720, H.264 + AAC, English voiceover; anyone with the link can watch)

## Status: SUBMITTED and confirmed

Submitted through Superteam Earn and confirmed received: Superteam
email "Submission Received!" on 11 Dec 2026, 00:11 WIB, for Long
Tail: AI Agents with Coingecko Data. Do not resubmit. Winners are
announced 22 Dec 2026 (1st $3,000 USDC + 1-year CoinGecko API Lite,
2nd $2,000 + Lite, 3rd $1,250 + Lite, 4th-5th 1-year Analyst).

## What Argus is

A token due-diligence agent for Solana. Give it a ticker or a mint address
and it writes a scored memo (GO / CAUTION / BLOCK) from live public data:
CoinGecko API (market data, venues, volatility, why-did-it-move,
comparables, new-pool scout) plus the Solana public RPC (mint/freeze
authority, supply cross-check). CLI (`python -m agent SOL`) and Web UI
(`python web/server.py`, then http://127.0.0.1:8080/).

## Verified state

- 23 agent functions mapped to 21 CoinGecko endpoints + 2 Solana RPC calls
  (API-FIDELITY.md, 9 Dec 2026). Every function traces to a real API
  function; no invented data. CoinGecko is the core data source; Solana RPC
  is the second source for security flags.
- Live memos: SOL 90 GO (first GO memo, keyed run 11 Dec 2026), QTC 60
  CAUTION, BONK 75 CAUTION, JUP 70 CAUTION. Audit verification memo SOL
  75 CAUTION (onchain reserve 401 in that run, correct rubric behavior,
  not a bug).
- CoinGecko Analyst (Pro) API key installed 11 Dec 2026 (hackathon
  access ends 31 Dec 2026). The client switches to pro-api.coingecko.com
  with header x-cg-pro-api-key when COINGECKO_API_KEY is set; keyless
  mode is unchanged. The key lives only in a local `.env` (gitignored,
  never committed). With the key, the holder fallback reads CoinGecko
  `/top_holders` when the public RPC rate limits `getTokenLargestAccounts`,
  which is how SOL reached GO 90 (top 10 holders 59.7%). Keyless runs
  still cap at 84 with holder concentration unknown. The two supply
  chart endpoints are Enterprise-only and return 401 even with the key.
- No secrets committed (secret scan clean, 9 Dec 2026; key string
  absent from all tracked files, 11 Dec 2026). `.env.example`
  contains placeholders only.

## Notes

- Screenshots: docs/screenshots/ (demo-reel.gif + 2 memo PNGs) are referenced
  by the README with local paths. This text-only snapshot push cannot carry
  binary files, so the three screenshots were uploaded to the GitHub repo
  via the browser right after the text push.
- The free CoinGecko Analyst API form was submitted 11 Dec 2026
  (~10:13 WIB) and the key arrived by email the same morning (10:14 WIB).
  Keyed test results: evidence/keyed-test-2026-12-11.md.
