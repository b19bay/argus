"""Render the 3-minute hackathon demo video from REAL agent output.

Reads terminal output verbatim from evidence/runs/*.txt (no invented
numbers), renders 1280x720 PNG frames with PIL (terminal frames +
title/problem/how-it-works/closing cards), then assembles them with
ffmpeg into a silent H.264 MP4 and a short GIF reel for the README.

Run from the repo root:
    python3 demo/render_video.py

Outputs:
    demo/argus-demo.mp4
    demo/frames/*.png            (one PNG per video frame)
    demo/frames/concat.txt       (ffmpeg concat list, reused for rebuilds)
    docs/screenshots/demo-reel.gif
    demo/script.md               (written by hand, not by this script)

Rules enforced by this script (it exits non-zero on violation):
  * zero em dash (U+2014) in every rendered string
  * every terminal frame is a verbatim slice of a real stdout file
  * final video duration <= 180 seconds (target 170 s = 2:50)
"""

import json
import os
import subprocess
import sys
import textwrap

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEMO_DIR = os.path.join(ROOT, "demo")
FRAMES_DIR = os.path.join(DEMO_DIR, "frames")
OUT_MP4 = os.path.join(DEMO_DIR, "argus-demo.mp4")
OUT_GIF = os.path.join(ROOT, "docs", "screenshots", "demo-reel.gif")

FONT_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
FONT_MONO_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
FONT_SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_SANS_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

WIDTH, HEIGHT = 1280, 720
BG = (13, 17, 23)
CARD_BG = (17, 24, 39)
FG = (230, 237, 243)
GREEN = (63, 185, 80)
YELLOW = (210, 153, 34)
RED = (248, 81, 73)
MUTED = (139, 148, 158)
DIVIDER = (48, 54, 61)
ACCENT = (88, 166, 255)

EM_DASH = "\u2014"
TARGET_TOTAL_S = 170


def check_no_em_dash(text, where):
    if EM_DASH in text:
        raise SystemExit("em dash found in %s: %r" % (where, text))


def load_font(path, size):
    return ImageFont.truetype(path, size)


def fmt_time(seconds):
    return "%d:%02d" % (seconds // 60, seconds % 60)


def base_frame(bg=CARD_BG):
    img = Image.new("RGB", (WIDTH, HEIGHT), bg)
    return img, ImageDraw.Draw(img)


def draw_progress(draw, start_s, total_s):
    """Thin progress bar + timecode at the bottom of every frame."""
    bar_y = HEIGHT - 10
    draw.rectangle([(0, bar_y), (WIDTH, bar_y + 4)], fill=DIVIDER)
    frac = start_s / float(total_s) if total_s else 0.0
    draw.rectangle(
        [(0, bar_y), (int(WIDTH * frac), bar_y + 4)], fill=GREEN
    )
    label = "%s / %s" % (fmt_time(start_s), fmt_time(total_s))
    font = load_font(FONT_MONO, 15)
    draw.text((WIDTH - 130, HEIGHT - 36), label, font=font, fill=MUTED)


# ---------------------------------------------------------------- cards

def render_card(path, kicker, title, body_lines, start_s, footer=None,
                title_size=40):
    """A text card: kicker, big title, wrapped body lines, optional footer."""
    for piece in [kicker, title] + list(body_lines) + ([footer] if footer else []):
        check_no_em_dash(piece, path)
    img, draw = base_frame()
    draw.text((70, 64), kicker, font=load_font(FONT_SANS_BOLD, 22), fill=GREEN)
    title_font = load_font(FONT_SANS_BOLD, title_size)
    wrapped_title = textwrap.wrap(title, width=34) or [""]
    y = 110
    for piece in wrapped_title:
        draw.text((70, y), piece, font=title_font, fill=FG)
        y += title_size + 12
    y += 18
    body_font = load_font(FONT_SANS, 26)
    for raw in body_lines:
        for piece in textwrap.wrap(raw, width=66) or [""]:
            draw.text((70, y), piece, font=body_font, fill=FG)
            y += 40
        y += 12
    if footer:
        draw.text((70, HEIGHT - 78), footer,
                  font=load_font(FONT_SANS, 22), fill=MUTED)
    draw_progress(draw, start_s, TARGET_TOTAL_S)
    img.save(path)
    print("wrote %s" % path)


# ------------------------------------------------------------- terminals

def read_stdout(name):
    path = os.path.join(ROOT, "evidence", "runs", name + "-stdout.txt")
    with open(path, encoding="utf-8") as handle:
        return [line.rstrip("\n") for line in handle]


def read_stderr_line(name):
    path = os.path.join(ROOT, "evidence", "runs", name + "-stderr.txt")
    with open(path, encoding="utf-8") as handle:
        lines = [line.rstrip("\n") for line in handle]
    return lines[-1]  # the "Saved memo to ..." line


def render_terminal(path, command, content_lines, title, start_s):
    """Verbatim terminal excerpt: command line, then stdout lines as-is."""
    check_no_em_dash(command, path)
    check_no_em_dash(title, path)
    for line in content_lines:
        check_no_em_dash(line, path)
    img, draw = base_frame(bg=BG)
    mono = load_font(FONT_MONO, 17)
    mono_bold = load_font(FONT_MONO_BOLD, 17)
    title_font = load_font(FONT_MONO_BOLD, 20)
    draw.text((28, 22), title, font=title_font, fill=GREEN)
    draw.line([(28, 58), (WIDTH - 28, 58)], fill=DIVIDER, width=1)
    y = 76
    line_height = 26
    max_chars = 118

    def draw_wrapped(raw):
        nonlocal y
        wrapped = textwrap.wrap(raw, width=max_chars) or [""]
        for piece in wrapped:
            if y > HEIGHT - 30:
                print("WARNING: frame %s overflow, dropped: %r"
                      % (os.path.basename(path), piece))
                return
            use_bold = piece.startswith("#") or piece.startswith("##")
            color = FG
            if piece.startswith("## DECISION"):
                color = YELLOW
                use_bold = True
            elif piece.startswith("$") or piece.startswith("Saved memo"):
                color = GREEN
            elif "mint authority LIVE" in piece:
                color = RED
                use_bold = True
            elif piece.startswith("- Supply mismatch"):
                color = YELLOW
                use_bold = True
            draw.text((28, y), piece,
                      font=mono_bold if use_bold else mono, fill=color)
            y += line_height

    draw_wrapped(command)
    draw_wrapped("")
    for raw in content_lines:
        draw_wrapped(raw)
    draw_progress(draw, start_s, TARGET_TOTAL_S)
    img.save(path)
    print("wrote %s" % path)


# ----------------------------------------------------------------- plan

# (filename, duration_s, kind, payload)
# Terminal slices are raw line ranges into evidence/runs/*-stdout.txt.
# QTC/SOL stdout line numbers were checked against the files on disk.
PLAN = [
    ("f01_title.png", 8, "card", dict(
        kicker="SUPERTEAM EARN X COINGECKO HACKATHON",
        title="Argus",
        body=[
            "A CLI agent that writes a due-diligence memo for any "
            "Solana token, from live CoinGecko data and Solana RPC.",
            "Track: Long Tail, AI Agents with CoinGecko Data.",
        ],
        footer="Data provided by CoinGecko.",
    )),
    ("f02_problem_a.png", 9, "card", dict(
        kicker="01  THE PROBLEM",
        title="Buying blind",
        body=[
            "Long-tail Solana tokens launch every day. A price chart "
            "tells you the token is moving.",
            "It never tells you if the mint authority is still live, "
            "or if anyone can freeze your wallet.",
        ],
    )),
    ("f03_problem_b.png", 8, "card", dict(
        kicker="01  THE PROBLEM",
        title="The check takes 2 minutes",
        body=[
            "This agent runs that check for you and writes the answer "
            "as a memo with a score.",
            "Every number cites its source endpoint and fetch time. "
            "What it cannot fetch, it writes as unavailable.",
        ],
    )),
    ("f04_demo_intro.png", 4, "card", dict(
        kicker="02  LIVE DEMO",
        title="The agent runs, for real",
        body=[
            "Two real runs, recorded 8 Dec 2026. No staged output.",
            "First SOL, the big token. Then Quantus, a long-tail token.",
        ],
    )),
    ("f05_sol_term1.png", 9, "terminal", dict(
        run="sol", command="$ python -m agent SOL",
        slice=(0, 20),
        title="argus  |  SOL run, real terminal output",
    )),
    ("f06_sol_term2.png", 9, "terminal", dict(
        run="sol", command="$ python -m agent SOL",
        slice=(21, 42),
        title="argus  |  SOL run, real terminal output",
    )),
    ("f07_sol_term3.png", 9, "terminal", dict(
        run="sol", command="$ python -m agent SOL",
        slice=(64, 82),
        title="argus  |  SOL run, mint checks (Solana RPC)",
    )),
    ("f08_sol_term4.png", 9, "terminal", dict(
        run="sol", command="$ python -m agent SOL",
        slice=(98, 113), tail_stderr=True,
        title="argus  |  SOL run, what was unavailable",
    )),
    ("f09_sol_memo.png", 9, "card", dict(
        kicker="02  LIVE DEMO  |  SOL MEMO",
        title="SOL: CAUTION 70 / 100",
        body=[
            "Price $59.40, market cap $35.28B, FDV $37.96B, "
            "volume 24h $3.88B.",
            "Mint authority renounced, freeze authority renounced. "
            "Holder concentration unknown, so no GO.",
            "Bands: 85 to 100 GO, 55 to 84 CAUTION, below 55 BLOCK.",
        ],
    )),
    ("f10_qtc_term1.png", 9, "terminal", dict(
        run="quantus", command="$ python -m agent Bn9oW3GVKQdgNJG5w5P53dbuZfUtAehwFAniZYry68T8",
        slice=(0, 20),
        title="argus  |  Quantus run, real terminal output",
    )),
    ("f11_qtc_term2.png", 9, "terminal", dict(
        run="quantus", command="$ python -m agent Bn9oW3GVKQdgNJG5w5P53dbuZfUtAehwFAniZYry68T8",
        slice=(21, 42),
        title="argus  |  Quantus run, real terminal output",
    )),
    ("f12_qtc_term3.png", 9, "terminal", dict(
        run="quantus", command="$ python -m agent Bn9oW3GVKQdgNJG5w5P53dbuZfUtAehwFAniZYry68T8",
        slice=(64, 82),
        title="argus  |  Quantus run, mint checks (Solana RPC)",
    )),
    ("f13_qtc_term4.png", 9, "terminal", dict(
        run="quantus", command="$ python -m agent Bn9oW3GVKQdgNJG5w5P53dbuZfUtAehwFAniZYry68T8",
        slice=(94, 109), tail_stderr=True,
        title="argus  |  Quantus run, what was unavailable",
    )),
    ("f14_qtc_finding.png", 11, "card", dict(
        kicker="02  LIVE DEMO  |  QUANTUS MEMO",
        title="QTC: CAUTION 55 / 100",
        body=[
            "Price $34.50, market cap $13.34M, FDV $201.38M, "
            "volume 24h $1.63M.",
            "Real finding: the mint authority is LIVE. Supply can "
            "still grow.",
            "Second finding: RPC supply 48,868 vs CoinGecko "
            "5,836,329, 99 percent apart. The memo flags it.",
        ],
    )),
    ("f15_pacing.png", 9, "card", dict(
        kicker="02  LIVE DEMO  |  WHY 2 MINUTES",
        title="One run takes about 2 minutes",
        body=[
            "The public CoinGecko API allows about 5 calls per "
            "minute. The agent makes at most 4, waits 15 seconds "
            "between calls, and honours Retry-After on a 429.",
            "Each memo: 8 CoinGecko calls, 0 rate limit hits. The "
            "video shows the run as moving frames, not 2 minutes "
            "of waiting.",
        ],
    )),
    ("f16_how.png", 13, "card", dict(
        kicker="03  HOW IT WORKS",
        title="CoinGecko moves the agent",
        body=[
            "CoinGecko: /coins/markets, /coins/{id}, "
            "/coins/{id}/market_chart, onchain token data, comparables.",
            "Solana RPC: getAccountInfo on the mint (mint authority, "
            "freeze authority, supply) and getTokenLargestAccounts.",
            "Scoring: authorities 30, liquidity 25, holders 15, "
            "activity 15, transparency 15.",
        ],
    )),
    ("f17_honesty.png", 12, "card", dict(
        kicker="03  HOW IT WORKS  |  HONEST LIMITS",
        title="What it cannot see, it says so",
        body=[
            "The onchain endpoints /info, /top_holders and /pools "
            "answer HTTP 401 without a key. Holder concentration is "
            "written as unavailable, and unknown holders cap the "
            "score at 84.",
            "No memo in this repo invents a holder share. That "
            "honesty is the point.",
        ],
    )),
    ("f18_closing.png", 15, "card", dict(
        kicker="04  TRY IT YOURSELF",
        title="Run it in 2 minutes",
        body=[
            "Clone the repo, pip install -r requirements.txt, then "
            "run: python -m agent SOL",
            "Next: a free demo key unlocks the gated onchain "
            "endpoints with no code change. Full holder data, same "
            "memo format.",
        ],
        footer="Data provided by CoinGecko. This memo is research, not financial advice.",
    )),
]


def main():
    os.makedirs(FRAMES_DIR, exist_ok=True)
    total = sum(item[1] for item in PLAN)
    if total > 180:
        raise SystemExit("plan total %d s exceeds the 180 s limit" % total)
    print("plan total: %d s (%s)" % (total, fmt_time(total)))

    stdout_cache = {}
    start = 0
    manifest = []
    for filename, duration, kind, payload in PLAN:
        path = os.path.join(FRAMES_DIR, filename)
        if kind == "card":
            render_card(path, payload["kicker"], payload["title"],
                        payload["body"], start,
                        footer=payload.get("footer"))
        else:
            run = payload["run"]
            if run not in stdout_cache:
                stdout_cache[run] = read_stdout(run)
            a, b = payload["slice"]
            lines = stdout_cache[run][a:b]
            if payload.get("tail_stderr"):
                lines = lines + ["", read_stderr_line(run)]
            render_terminal(path, payload["command"], lines,
                            payload["title"], start)
        manifest.append({"file": filename, "start_s": start,
                         "duration_s": duration, "kind": kind})
        start += duration

    with open(os.path.join(DEMO_DIR, "frames_manifest.json"), "w",
              encoding="utf-8") as handle:
        json.dump({"total_s": total, "frames": manifest}, handle, indent=2)

    # ffmpeg concat list (last file repeated without duration, per the
    # concat demuxer contract).
    concat_path = os.path.join(FRAMES_DIR, "concat.txt")
    with open(concat_path, "w", encoding="utf-8") as handle:
        for item in manifest:
            handle.write("file '%s'\n" % item["file"])
            handle.write("duration %d\n" % item["duration_s"])
        # Repeat the last file with a near-zero duration: without this
        # the concat demuxer replays it for a full extra segment.
        handle.write("file '%s'\n" % manifest[-1]["file"])
        handle.write("duration 0.04\n")

    cmd = [
        "ffmpeg", "-y", "-f", "concat", "-safe", "0",
        "-i", concat_path,
        "-vf", "fps=30,format=yuv420p",
        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-movflags", "+faststart", "-t", "170",
        OUT_MP4,
    ]
    print("running: %s" % " ".join(cmd))
    subprocess.run(cmd, check=True)

    # Short GIF reel for the README (title, SOL memo, QTC mint check,
    # QTC finding, closing), 640x360, about 7 seconds.
    gif_frames = ["f01_title.png", "f09_sol_memo.png", "f12_qtc_term3.png",
                  "f14_qtc_finding.png", "f18_closing.png"]
    gif_concat = os.path.join(FRAMES_DIR, "concat_gif.txt")
    with open(gif_concat, "w", encoding="utf-8") as handle:
        for name in gif_frames:
            handle.write("file '%s'\n" % name)
            handle.write("duration 1.4\n")
        handle.write("file '%s'\n" % gif_frames[-1])
        handle.write("duration 0.04\n")
    subprocess.run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", gif_concat,
        "-vf", "fps=10,scale=640:360:flags=lanczos,split[s0][s1];"
               "[s0]palettegen=max_colors=256[p];[s1][p]paletteuse",
        "-loop", "0", OUT_GIF,
    ], check=True)

    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "format=duration", "-show_entries", "stream=codec_name,width,height",
         "-of", "default=noprint_wrappers=1", OUT_MP4],
        capture_output=True, text=True, check=True)
    print(probe.stdout)
    print("GIF: %s (%d bytes)" % (OUT_GIF, os.path.getsize(OUT_GIF)))
    print("MP4: %s (%d bytes)" % (OUT_MP4, os.path.getsize(OUT_MP4)))


if __name__ == "__main__":
    main()
