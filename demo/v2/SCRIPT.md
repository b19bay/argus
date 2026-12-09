# Demo v2 - Scene script (as built)

Video: `demo/token-due-diligence-agent-demo-v2.mp4` (170 detik, 1280x720, H.264 + VO Inggris).
Built as ONE HyperFrames composition (`demo/v2/hf/index.html`, single paused GSAP timeline,
170 s, 7 scenes), rendered to silent MP4, then VO mixed in with ffmpeg. The plan in
`SCENES.md` said "per-scene clips + concat"; the build uses one composition instead, because
a single timeline keeps the progress bar and the SOL-to-QTC crossfades continuous. Same
visuals, same timings as the plan. All numbers from `demo/v2/data.json` (memo nyata).
0 em dash in all on-screen text (checked with Python).

## Engines per scene (as built)

| Scene | Engine | Why |
| --- | --- | --- |
| S1 Intro | HyperFrames | Animated price line + token cards + kinetic title from code; exact numbers; deterministic; smoke-tested on this VM |
| S2 Input | HyperFrames | Typing animation + token cards; exact numbers; no screen recording needed |
| S3 API call | HyperFrames | Animated flow diagram (agent - API - data) + verbatim terminal replay; one render pipeline |
| S4 Checks | HyperFrames | Animated badges + range chart SVG from memo points + "UNKNOWN" gauge; all from code |
| S5 Score | HyperFrames | Animated arc gauge + breakdown bars; exact numbers, needle sweeps |
| S6 Memo | HyperFrames + real memo screenshots | The visual IS the real document (1280x720); HyperFrames only shows it and animates the highlights |
| S7 Closing | HyperFrames | Typed run commands + info cards; same design system as the rest |

Not used: lemo-opuscar (painted plates, imprecise for exact numbers/gauges/terminal text);
Remotion (same capability, heavier 337-package scaffold); effectcraft (alpha, .ecproj JSON
slower for text-dense scenes); huashu-motion (30 s launch-film tool, not a multi-scene data
story tool); PIL-text (v1, REJECTED by the user). media.generate_video never called
(region-blocked for this account).

## Voiceover script (verbatim, as recorded)

Voice: Kore, Gemini TTS (gemini-3.8-flash-tts). Files: `demo/v2/vo/seg1-7.wav`.

- seg1 (0:00-0:20, 15.63 s): "Every day, thousands of new tokens appear on Solana. Most of them are noise, and a few are traps. Prices move fast, but price alone never tells you if a token is safe to touch. This agent does the homework first: it reads live market data and on-chain facts, and it writes a short memo that says plainly whether a token is worth a closer look."
- seg2 (0:20-0:40, 13.37 s): "It starts with one input. Type a ticker, like S O L, or paste a mint address. The agent takes that one string and builds the whole investigation around it. Nothing else to configure."
- seg3 (0:40-1:05, 24.87 s): "Then the agent calls CoinGecko. Eight calls, one run: price, market cap, volume, thirty days of history, and the token info. This is a real run, recorded on the eighth of December. It stays under the public limit, four calls a minute, fifteen seconds apart, and it never hit a rate limit."
- seg4 (1:05-1:35, 27.37 s): "Next, five checks. One: mint authority. Solana renounced it, so supply cannot grow. Quantus did not: its mint authority is still live. Two: freeze authority, renounced on both. Three: liquidity. Solana fell thirty three percent in thirty days, and the chart shows the real range. Four: holder concentration. That number is not available, so the memo says unknown instead of inventing one."
- seg5 (1:35-1:55, 17.97 s): "The checks become a score. Solana: seventy out of a hundred, caution. Quantus: fifty five, also caution, dragged down by that live mint authority and a supply mismatch of ninety nine percent."
- seg6 (1:55-2:20, 14.00 s): "The result is a memo, not a dashboard. One page, every figure with its source and the time it was fetched. Solana: caution, seventy. Quantus: caution, fifty five. A human reads this in a minute and knows what to check next."
- seg7 (2:20-2:50, 17.85 s): "You can run it yourself: pip install, then python minus m agent S O L. A free demo key unlocks the on-chain endpoints with no code change. Data provided by CoinGecko. Research, not financial advice."

## Scene notes (as built)

- S1: pulse line is decorative (no axis, no numbers). Token cards show memo prices only.
- S2: address shown truncated (Bn9oW3GV...68T8); full address is in the memo (S6).
- S3: terminal shows the documented command `$ python -m agent SOL` (also visible in the
  real memo screenshot) followed by verbatim lines from `evidence/runs/sol-stdout.txt`,
  labeled on screen "Real run output, 8 Dec 2026, replayed verbatim". The stdout files
  contain memo text only, no command line and no "Saved memo" line; nothing was invented
  as captured output (see `data.json`, terminal_excerpts.gap).
- S4: chart uses memo points only (start $89.21, end $59.43, high $89.61, low $53.95),
  labeled "30-day range, memo-verified points". The 721-point series was not stored and
  was not reconstructed.
- S5: gauge bands GO 85-100 green, CAUTION 55-84 amber, BLOCK below 55 red. Needle sweep
  is native SVG rotate (GSAP svgOrigin did not render the needle in snapshots; fixed with
  attr transform rotate, verified at 99 s and 109 s).
- S6: real memo screenshots fullscreen; amber highlight boxes over the DECISION and Score
  lines (SOL) and the Score line + mint LIVE bullet (QTC). A dark top bar sits behind the
  step label so it stays readable over the screenshot header.
- S7: commands typed with a stepped clip reveal; output line "DECISION: CAUTION -
  Score: 70 / 100" is the real memo decision.

## Deviations from the plan in SCENES.md

- One 170 s composition instead of per-scene clips + concat (same visuals and timings).
- The QTC "?" badge pops once instead of blinking; no blinking terminal cursor.
- Chart labels repositioned after a snapshot showed "30d high" and "start" overlapping.

## Verification log

- `hyperframes check`: ok True, 0 errors (lint 0 errors / 10 structural warnings,
  runtime/layout/motion/contrast 0 errors). Fixed during the build: repeated-fromTo
  baseline warning, dot path crossing the API box, chip row covering box subtitles,
  needle not rendering (svgOrigin), chart label overlap, step label over memo header.
- Snapshots read before render: 10 s (intro), 30 s (input), 55 s (API + terminal),
  80 s and 84 s (checks + chart), 97.5/99/100 s (SOL gauge), 109/110 s (QTC gauge),
  125 s (SOL memo + highlights), 155 s (closing).
- After render: ffprobe (duration, 1280x720, H.264, audio stream) + 6+ extracted frames
  read (see the delivery report for the one-line read per frame).
