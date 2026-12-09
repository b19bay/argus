# Submission: Argus — Superteam x CoinGecko Hackathon

Track: Long Tail: AI Agents with Coingecko Data
Project: Argus — the hundred-eyed watcher of Solana tokens
Version: argus 0.1.0
Repo: https://github.com/b19bay/argus (public; see status note below)
Demo video: https://drive.google.com/file/d/1aCuMTbDuTOI-5uq1uU1HcPUwN-E0NKpf/view?usp=drivesdk
(177.5 seconds, 1280x720, H.264 + AAC, English voiceover; anyone with the link can watch)

## What Argus is

A token due-diligence agent for Solana. Give it a ticker or a mint address
and it writes a scored memo (GO / CAUTION / BLOCK) from live public data:
CoinGecko API (market data, venues, volatility, why-did-it-move,
comparables, new-pool scout) plus the Solana public RPC (mint/freeze
authority, supply cross-check). CLI (`python -m agent SOL`) and Web UI
(`python web/server.py`, then http://127.0.0.1:8080/).

## Verified state at submission

- 23 agent functions mapped to 21 CoinGecko endpoints + 2 Solana RPC calls
  (API-FIDELITY.md, 9 Dec 2026). Every function traces to a real API
  function; no invented data. CoinGecko is the core data source; Solana RPC
  is the second source for security flags.
- Live memos: SOL 84 CAUTION, QTC 60 CAUTION, JUP 70 CAUTION, BONK 75
  CAUTION. Audit verification memo SOL 75 CAUTION (onchain reserve 401 in
  that run, correct rubric behavior, not a bug).
- No API key needed; optional free CoinGecko demo key via COINGECKO_API_KEY
  unlocks gated onchain endpoints. No secrets committed (secret scan clean,
  9 Dec 2026). `.env.example` contains placeholders only.
- Honest limits: without an Analyst key, holder concentration is unknown,
  so no memo can reach GO (score cap 84). Endpoint onchain 401 without a
  key is recorded as unavailable, never invented.

## Status notes (9 Dec 2026)

- GitHub repo: this file is part of the first snapshot push. The repo is
  created public and empty in the browser first (the GitHub App API
  returns 403 for repository creation), then this snapshot is pushed.
  Updates may still land before the 15 Dec deadline; they will be pushed
  to the same repo.
- Screenshots: docs/screenshots/ (demo-reel.gif + 2 memo PNGs) are referenced
  by the README with local paths. This text-only snapshot push cannot carry
  binary files, so the three screenshots are uploaded to the GitHub repo
  via the browser right after the text push (same session that creates the
  repo). Their Drive copies also exist; public sharing of those three
  files is pending a sharing approval that timed out and must not be
  retried without the user asking.
- Superteam form: to be submitted via the listing page after the repo and
  video links above are live. This file is updated with the confirmation
  once the form is sent.
