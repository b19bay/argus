# Demo video script: Argus

Video: `demo/argus-demo.mp4`
Length: 170 seconds (2:50), silent, H.264, 1280x720, no audio track.
Render: `python3 demo/render_video.py` (PIL + ffmpeg, deterministic rebuild).
Hackathon: Superteam Earn x CoinGecko, track "Long Tail: AI Agents with
Coingecko Data". Submit before 15 Dec 2026 23:59 UTC.

## Segment plan

| Time | Segment | Frame(s) | What the viewer sees |
| --- | --- | --- | --- |
| 0:00-0:08 | Title card | f01 | Project name, one sentence, "Data provided by CoinGecko" |
| 0:08-0:17 | Problem A | f02 | Buying a long-tail token without a mint/freeze check is buying blind |
| 0:17-0:25 | Problem B | f03 | The agent runs that check in about 2 minutes and writes a scored memo |
| 0:25-0:29 | Demo intro | f04 | Two real runs, recorded 8 Dec 2026, no staged output |
| 0:29-1:05 | SOL run, live terminal | f05-f08 | Real stdout of `python -m agent SOL`, 4 frames, 9 s each |
| 1:05-1:14 | SOL memo card | f09 | SOL: CAUTION 70 / 100, price, market cap, FDV, volume, authorities |
| 1:14-1:50 | Quantus run, live terminal | f10-f13 | Real stdout of the QTC run by mint address, 4 frames, 9 s each |
| 1:50-2:01 | QTC finding card | f14 | QTC: CAUTION 55 / 100, live mint authority, supply mismatch 99 percent |
| 2:01-2:10 | Pacing card | f15 | Why one run takes about 2 minutes: max 4 calls per minute, 15 s pacing |
| 2:10-2:23 | How it works | f16 | CoinGecko endpoints, Solana RPC calls, scoring weights |
| 2:23-2:35 | Honest limits | f17 | Onchain /info, /top_holders, /pools answer HTTP 401 without a key; unknown holders cap the score at 84 |
| 2:35-2:50 | Closing | f18 | Clone, install, `python -m agent SOL`; a free demo key unlocks the gated endpoints with no code change |

## Frame list (source of every frame)

Terminal frames are verbatim slices of the captured stdout files. Line
numbers are 0-based into the file named. Nothing in them was edited,
reordered, or retyped. Card frames use only numbers listed in the
verification table below.

| Frame | Time | Type | Source |
| --- | --- | --- | --- |
| f01_title.png | 0:00-0:08 | card | Title text (no numbers) |
| f02_problem_a.png | 0:08-0:17 | card | Problem text (no numbers) |
| f03_problem_b.png | 0:17-0:25 | card | "about 2 minutes" (see verification) |
| f04_demo_intro.png | 0:25-0:29 | card | "8 Dec 2026" (run dates in the stdout files) |
| f05_sol_term1.png | 0:29-0:38 | terminal | evidence/runs/sol-stdout.txt lines 0-19 |
| f06_sol_term2.png | 0:38-0:47 | terminal | evidence/runs/sol-stdout.txt lines 21-41 |
| f07_sol_term3.png | 0:47-0:56 | terminal | evidence/runs/sol-stdout.txt lines 64-81 |
| f08_sol_term4.png | 0:56-1:05 | terminal | evidence/runs/sol-stdout.txt lines 98-112 + stderr "Saved memo" line |
| f09_sol_memo.png | 1:05-1:14 | card | SOL memo card (numbers verified below) |
| f10_qtc_term1.png | 1:14-1:23 | terminal | evidence/runs/quantus-stdout.txt lines 0-19 |
| f11_qtc_term2.png | 1:23-1:32 | terminal | evidence/runs/quantus-stdout.txt lines 21-41 |
| f12_qtc_term3.png | 1:32-1:41 | terminal | evidence/runs/quantus-stdout.txt lines 64-81 |
| f13_qtc_term4.png | 1:41-1:50 | terminal | evidence/runs/quantus-stdout.txt lines 94-108 + stderr "Saved memo" line |
| f14_qtc_finding.png | 1:50-2:01 | card | QTC finding card (numbers verified below) |
| f15_pacing.png | 2:01-2:10 | card | Pacing rules (see verification) |
| f16_how.png | 2:10-2:23 | card | Endpoints + scoring weights (README + memo) |
| f17_honesty.png | 2:23-2:35 | card | 401 endpoints + cap 84 (README + memo) |
| f18_closing.png | 2:35-2:50 | card | Run command (README) + demo key next step (README) |

## On-screen text (exact card wording)

Title: "Argus. A CLI agent that writes a
due-diligence memo for any Solana token, from live CoinGecko data and
Solana RPC. Track: Long Tail, AI Agents with CoinGecko Data. Data
provided by CoinGecko."

Problem: "Long-tail Solana tokens launch every day. A price chart tells
you the token is moving. It never tells you if the mint authority is
still live, or if anyone can freeze your wallet. This agent runs that
check for you and writes the answer as a memo with a score. Every
number cites its source endpoint and fetch time. What it cannot fetch,
it writes as unavailable."

Demo intro: "Two real runs, recorded 8 Dec 2026. No staged output.
First SOL, the big token. Then Quantus, a long-tail token."

SOL memo card: "SOL: CAUTION 70 / 100. Price $59.40, market cap $35.28B,
FDV $37.96B, volume 24h $3.88B. Mint authority renounced, freeze
authority renounced. Holder concentration unknown, so no GO. Bands: 85
to 100 GO, 55 to 84 CAUTION, below 55 BLOCK."

QTC finding card: "QTC: CAUTION 55 / 100. Price $34.50, market cap
$13.34M, FDV $201.38M, volume 24h $1.63M. Real finding: the mint
authority is LIVE. Supply can still grow. Second finding: RPC supply
48,868 vs CoinGecko 5,836,329, 99 percent apart. The memo flags it."

Pacing card: "One run takes about 2 minutes. The public CoinGecko API
allows about 5 calls per minute. The agent makes at most 4, waits 15
seconds between calls, and honours Retry-After on a 429. Each memo: 8
CoinGecko calls, 0 rate limit hits. The video shows the run as moving
frames, not 2 minutes of waiting."

How it works: "CoinGecko: /coins/markets, /coins/{id},
/coins/{id}/market_chart, onchain token data, comparables. Solana RPC:
getAccountInfo on the mint (mint authority, freeze authority, supply)
and getTokenLargestAccounts. Scoring: authorities 30, liquidity 25,
holders 15, activity 15, transparency 15."

Honest limits: "The onchain endpoints /info, /top_holders and /pools
answer HTTP 401 without a key. Holder concentration is written as
unavailable, and unknown holders cap the score at 84. No memo in this
repo invents a holder share. That honesty is the point."

Closing: "Clone the repo, pip install -r requirements.txt, then run:
python -m agent SOL. Next: a free demo key unlocks the gated onchain
endpoints with no code change. Full holder data, same memo format. Data
provided by CoinGecko. This memo is research, not financial advice."

## Number verification (every number in the video, checked 8 Dec 2026)

All card numbers were matched character for character against the
source listed. Terminal frames need no separate check: they are
verbatim slices of the stdout files.

| Number in video | Source |
| --- | --- |
| SOL 70 / 100, CAUTION | evidence/runs/sol-stdout.txt line 7; memos/SOL-2026-12-08.md is a LATER run, see note below |
| SOL price $59.40 | sol-stdout.txt line 35 |
| SOL market cap $35.28B | sol-stdout.txt line 36 |
| SOL FDV $37.96B | sol-stdout.txt line 37 |
| SOL volume 24h $3.88B | sol-stdout.txt line 38 |
| Bands 85-100 GO, 55-84 CAUTION, below 55 BLOCK | sol-stdout.txt line 7; README scoring rules |
| QTC 55 / 100, CAUTION | evidence/runs/quantus-stdout.txt line 7; memos/QTC-2026-12-08.md |
| QTC price $34.50 | quantus-stdout.txt line 35 |
| QTC market cap $13.34M | quantus-stdout.txt line 36 |
| QTC FDV $201.38M | quantus-stdout.txt line 37 |
| QTC volume 24h $1.63M | quantus-stdout.txt line 38 |
| QTC RPC supply 48,868 vs CoinGecko 5,836,329, 99 percent apart | quantus-stdout.txt line 70; QTC memo "Solana mint checks" |
| Mint authority LIVE (QTC) | quantus-stdout.txt line 12; QTC memo score breakdown |
| About 2 minutes per run | evidence/test-runs.md ("Each run takes about 2-2.5 minutes"); SOL stdout source timestamps 03:31:23Z to 03:33:07Z |
| About 5 calls per minute, public API | README "Rate limits (keyless)" |
| Max 4 calls per minute, 15 seconds between calls | sol-stdout.txt line 122; quantus-stdout.txt line 118 |
| 8 CoinGecko calls, 0 rate limit hits | sol-stdout.txt line 120; quantus-stdout.txt line 116; both stderr "Saved memo" lines |
| Scoring weights 30 / 25 / 15 / 15 / 15 | README "Scoring rules" table; both memos |
| /info, /top_holders, /pools HTTP 401 without a key | sol-stdout.txt lines 101-103; quantus-stdout.txt lines 97-99; README endpoint table |
| Unknown holders cap the score at 84 | README "Scoring rules" (hard caps) and "Known limitations" |
| 8 Dec 2026 run dates | stdout "Generated" lines (SOL 03:33:43Z, QTC 03:31:15Z) |

## Known discrepancy (flagged, not hidden)

`memos/SOL-2026-12-08.md` on disk now shows a LATER SOL run
(generated 2026-12-08T03:38:17Z): CAUTION 84, price $59.45, market cap
$35.31B, liquidity 25/25 with deep onchain reserve $16.05B. That run
overwrote the memo file after the stdout in `evidence/runs/` was
captured (03:33:43Z, CAUTION 70, $59.40, $35.28B). The video uses the
captured stdout run consistently, because that is the run documented in
`evidence/test-runs.md` and the README excerpt, and because a video
must not mix two runs of the same token. Before submission, the
coordinator should decide: either re-capture the SOL stdout for the
84 run and re-render, or restore the 70 memo so memo, stdout, README,
and video all describe one run. The QTC and JUP memos match their
stdout files exactly; only SOL is affected. The README sentence "none
of the three test memos scores above 70" is also stale against the
current SOL memo file (84).

## Rebuild

```bash
cd argus
python3 demo/render_video.py
```

The script re-renders all 18 frames, rebuilds the MP4 and the GIF,
asserts zero em dash in every rendered string, and prints ffprobe
output. It refuses to build a plan longer than 180 seconds.

## README assets

Existing: `docs/screenshots/screenshot-sol-memo.png`,
`docs/screenshots/screenshot-qtc-memo.png` (rendered by
`evidence/render_screenshots.py` from the same real output).
Added by this video build: `docs/screenshots/demo-reel.gif` (640x360,
about 8 seconds, 5 frames: title, SOL memo card, QTC mint-check
terminal, QTC finding card, closing).
