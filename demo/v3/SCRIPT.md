# Demo v3 - Scene script (as built)

Renamed 9 Des 2026: proyek kini bernama Argus (dulu "Token Due-Diligence Agent").

Video: `demo/argus-demo-v3.mp4` (177.5 detik, 1280x720, H.264 + VO Inggris).
Built as ONE HyperFrames composition (`demo/v3/hf/index.html`, single paused GSAP timeline,
177.5 s, 10 scenes), rendered to silent MP4, then VO mixed in with ffmpeg.
All numbers from the LATEST memos in `memos/` (8 Dec 2026, API maximization runs).
0 em dash in all on-screen text and VO script (checked with Python).

## Number manifest (latest memos, the only source used)

- SOL (memos/SOL-2026-12-08.md, generated 06:16:36Z): price $59.86, mcap $35.55B,
  FDV $38.24B, volume 24h $3.91B, 24h -2.90%, 7d -18.57%, 30d -32.96%.
  Score 84 / 100 (raw 85), CAUTION, cap: unknown holder concentration caps at 84.
  Breakdown: authorities 30/30, liquidity 25/25 (reserve $16.05B, 100 venues,
  median spread 0.02%), holders 0/15, activity 15/15, transparency 15/15.
  Volatility 7d: widest +15.42%, up +6.13%, down -7.17%, range $53.21-$73.98,
  sits 29%. 30d high $89.6071, low $53.9469. Category Smart Contract Platform
  -0.74%, market -1.98%, BTC dominance 54.34%, fear/greed 12 extreme fear,
  trending rank 10. Mint + freeze renounced. Top venue Binance SOL/USDT
  $258.20M, spread 0.02%; cost to move 2% $1.28M up / $1.85M down.
- QTC (memos/QTC-2026-12-08.md, generated 06:20:12Z): price $34.93, mcap $13.52M,
  FDV $203.89M, volume 24h $1.58M, 24h -9.34%, 7d +42.59%, 30d -44.75%.
  Score 60 / 100 (raw 60), CAUTION. Breakdown: authorities 15/30 (mint LIVE at
  FvULawNPGBbuwYus74ECaQoV1oH9Tk6XPN7VPN51NYds, freeze renounced), liquidity
  15/25 (27 tickers, median spread 0.60%), holders 0/15, activity 15/15,
  transparency 15/15. Volatility 7d: widest +38.49%, up +42.91%, down -19.94%,
  range $23.57-$69.24, sits 24%. Supply mismatch: RPC 49,039 vs CoinGecko
  5,836,328, 99% apart. Category Layer 1 (L1) -0.86%, market -2.04%, trending
  rank 3. Top venue Raydium $473.06K, spread 0.60%.
- BONK (memos/BONK-2026-12-08.md, generated 06:12:22Z): price $0.00000195,
  mcap $171.08M, FDV $171.08M, volume 24h $20.69M, 24h +0.64%, 7d -10.97%,
  30d -29.93%. Score 75 / 100 (raw 75), CAUTION. Breakdown: authorities 30/30,
  liquidity 15/25 (100 tickers, median spread 0.51%), holders 0/15, activity
  15/15, transparency 15/15. Volatility 7d: widest +19.41%, up +4.46%,
  down -12.82%, range $0.00000162-$0.00000223, sits 51%. Category Meme +0.96%,
  market -1.98%, fear/greed 12. Top venue BloFin BONK/USDT $2.60M, spread 1.53%.
- Comparables (SOL memo, /coins/markets): LINK $7.43, mcap $5.70B, vol $203.74M,
  7d -20.52%, 30d -30.71%; WBTC $47,533, mcap $5.58B, vol $243.67M, 7d -21.29%,
  30d -37.17%.
- Scout (evidence/scout-new-2026-12-08.txt, fetched 06:20:26Z): GCR/SOL FDV
  $7,621.03, reserve $3,765.84, volume $2,429.46, created 06:19:01Z;
  GTA$$$$AA FDV $1,783.96, reserve $778.59, volume $46.32;
  Peace FDV $2,185.12, reserve $1,698.41, volume $701.81;
  -_- FDV $6,315.98, reserve $11,817.79, volume $427.25;
  YI FDV $756.05, reserve $599.63, volume $0.06.
- JUP tidak tampil di v3: memo JUP (03:28 UTC) berasal dari sebelum API
  maximization dan tidak punya seksi volatilitas/venues; memakai angkanya akan
  mencampur dua generasi memo.

## Voiceover script (verbatim, as recorded)

Voice: Kore, Gemini TTS (gemini-3.8-flash-tts). Files: `demo/v3/vo/seg1-10.wav`.
Total spoken time: 175.53 s. Scene durations are VO + 0.2 s each.

- seg1 (0:00-0:18.9, 18.73 s): "Every day, thousands of new tokens appear on Solana. Most are noise. A few are traps. Price alone never tells you if a token is safe to touch. This agent does the homework first. It reads live market data and on-chain facts, then writes a short memo that says plainly what to check next."
- seg2 (0:18.9-0:35.5, 16.38 s): "It starts with one input. Type a ticker, like S O L, and the Solana card pops up at fifty nine dollars eighty six. Or paste a mint address, and Quantus appears at thirty four dollars ninety three. One string, and the whole investigation begins."
- seg3 (0:35.5-1:00.1, 24.41 s): "Next, the safety checks. Solana renounced its mint authority, so supply cannot grow. Quantus did not. Its mint authority is still live, so supply can still grow. Freeze authority is renounced on both, so no holder can be frozen. And Quantus trips a second alarm: its on-chain supply is ninety nine percent apart from the CoinGecko figure."
- seg4 (1:00.1-1:17.9, 17.65 s): "Then the market data. Solana: fifty nine dollars eighty six, market cap thirty five point five five billion, volume three point nine one billion in twenty four hours. Quantus: thirty four dollars ninety three, market cap thirteen point five two million."
- seg5 (1:17.9-1:33.6, 15.50 s): "Liquidity and venues. Solana sits on one hundred venues with a median spread of zero point zero two percent, and sixteen billion dollars of on-chain reserve. Quantus has twenty seven venues, spread zero point six percent."
- seg6 (1:33.6-1:47.0, 13.16 s): "Seven day volatility. Solana swung fifteen point four two percent at its widest. Quantus moved far more: thirty eight point four nine, with a single day jump of forty two point nine one."
- seg7 (1:47.0-2:00.7, 13.48 s): "Why did it move? Solana fell with the whole market, fear and greed at twelve, extreme fear. Quantus is different: up forty two point five nine percent in seven days, its own move."
- seg8 (2:00.7-2:13.4, 12.51 s): "Comparables put each token next to its peers. Solana beside Chainlink at seven dollars forty three and Wrapped Bitcoin at forty seven thousand five hundred thirty three. No token is judged alone."
- seg9 (2:13.4-2:28.3, 14.72 s): "Scout mode watches what is brand new. The newest Solana pool: G C R, created one minute before the check, reserve three thousand seven hundred sixty five dollars. One command turns it into a full memo."
- seg10 (2:28.3-2:57.5, 28.97 s): "All of it becomes a score. Solana: eighty four, caution, capped because holder concentration is unknown. Quantus: sixty, caution, dragged down by the live mint authority. Bonk: seventy five. The memo prints every figure with its source. Run it yourself: pip install, then python minus m agent S O L. Data provided by CoinGecko. Research, not financial advice."

## VO production notes

- seg1: the first regeneration attempt (shorter text) hit the free-tier quota
  (3 requests/minute, gemini-3.8-flash-tts) and failed; the ORIGINAL longer
  seg1.wav (18.73 s, text above) was kept and the scene was sized to it.
  No other segment was affected. The script above records the audio as it is.
- seg4 and seg5 were regenerated shorter after the first take ran long
  (seg4 26.37 s, seg5 19.43 s); the script above records the final takes.
- BONK market numbers are NOT spoken in seg4 (scene too short at Kore pace);
  BONK appears spoken in seg10 (score 75) and on screen in S4, S5, S6, S7, S10.
  No number is spoken that is not also on screen or in the memo.
- Total VO 175.53 s vs video 177.5 s: every scene has 0.2 s of headroom; no
  segment was sped up (the TTS CLI has no rate option).

## Scene notes (as built)

- S1: two animated price lines (teal + orange); BONK price at 38px so
  $0.00000195 fits its card (check flagged a 2.64px overflow at 46px).
- S2: address shown truncated (Bn9oW3GV...68T8); full address is in S9/S10
  and the memo.
- S3: RPC supply bar drawn at 2% (real share 0.84%) so the sliver is visible;
  both exact figures are printed above the bars.
- S4: volume bars are LOG-scaled (label on screen): SOL 100%, QTC 17%,
  BONK 44%. Linear bars would hide QTC and BONK entirely.
- S5: venue bars are linear by venue count (SOL 100, QTC 27, BONK 100).
  QTC/BONK "no on-chain reserve data (401)" is stated honestly on screen.
- S6: range dots sit at the memo's stated range positions (SOL 29%, QTC 24%,
  BONK 51%).
- S9: pool figures rounded to whole dollars on screen (FDV $7,621 vs
  $7,621.03 in evidence); full precision is in evidence/scout-new-2026-12-08.txt.
- S10: gauges sweep simultaneously (SOL 84, QTC 60, BONK 75); needle angles
  -120 + score x 2.4 degrees. Memo panel quotes the real memos verbatim.
  The run commands are typed live; output line is the real SOL decision.

## Verification log

- `hyperframes check`: 0 errors (see SCENES.md for warnings handled).
- Snapshots read before render: 8, 25, 45, 56, 68, 85, 100, 114, 127, 140,
  152, 153, 164, 172, 176 s (plus re-checks at 56 and 114 after layout fixes).
- After render: ffprobe (duration, 1280x720, H.264, audio stream) +
  volumedetect + 8+ extracted frames read (see the delivery report).
