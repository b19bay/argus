"""Render README screenshots from real agent output (no invented text).

Reads lines verbatim from evidence/runs/*.txt and memos/*.md, wraps
them, and draws terminal-style PNG frames (1280x720, dark background,
monospace). Run from the repo root:
    python3 evidence/render_screenshots.py
"""

import os
import textwrap

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
FONT_BOLD_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
WIDTH, HEIGHT = 1280, 720
BG = (13, 17, 23)
FG = (230, 237, 243)
GREEN = (63, 185, 80)
YELLOW = (210, 153, 34)
MUTED = (139, 148, 158)


def load_font(bold=False, size=17):
    path = FONT_BOLD_PATH if bold else FONT_PATH
    return ImageFont.truetype(path, size)


def render(lines, out_path, title):
    img = Image.new("RGB", (WIDTH, HEIGHT), BG)
    draw = ImageDraw.Draw(img)
    font = load_font(size=17)
    bold = load_font(bold=True, size=17)
    title_font = load_font(bold=True, size=20)
    draw.text((28, 22), title, font=title_font, fill=GREEN)
    draw.line([(28, 58), (WIDTH - 28, 58)], fill=(48, 54, 61), width=1)
    y = 76
    line_height = 26
    max_chars = 118
    for raw in lines:
        wrapped = textwrap.wrap(raw, width=max_chars) or [""]
        for piece in wrapped:
            if y > HEIGHT - 30:
                break
            use_bold = piece.startswith("#") or piece.startswith("##")
            color = FG
            if piece.startswith("## DECISION"):
                color = YELLOW
                use_bold = True
            elif piece.startswith("$") or piece.startswith("python"):
                color = GREEN
            draw.text(
                (28, y), piece, font=bold if use_bold else font, fill=color
            )
            y += line_height
    img.save(out_path)
    print("wrote %s (%d bytes)" % (out_path, os.path.getsize(out_path)))


def read_lines(path, start=0, count=24):
    with open(path, encoding="utf-8") as handle:
        all_lines = [line.rstrip("\n") for line in handle]
    return all_lines[start:start + count]


def main():
    out_dir = os.path.join(ROOT, "docs", "screenshots")
    os.makedirs(out_dir, exist_ok=True)
    sol = read_lines(
        os.path.join(ROOT, "evidence", "runs", "sol-stdout.txt"), 0, 24
    )
    render(
        ["$ python -m agent SOL", ""] + sol,
        os.path.join(out_dir, "screenshot-sol-memo.png"),
        "argus  |  SOL memo (real output)",
    )
    qtc = read_lines(
        os.path.join(ROOT, "memos", "QTC-2026-12-08.md"), 0, 24
    )
    render(
        ["$ python -m agent Bn9oW3GVKQdgNJG5w5P53dbuZfUtAehwFAniZYry68T8", ""] + qtc,
        os.path.join(out_dir, "screenshot-qtc-memo.png"),
        "argus  |  Quantus memo (real output)",
    )


if __name__ == "__main__":
    main()
