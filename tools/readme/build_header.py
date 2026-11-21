#!/usr/bin/env python3
"""Build the README header and loop diagram SVGs for this repo.

Usage: python3 -I tools/readme/build_header.py
Writes: assets/readme/header.svg, assets/readme/loop.svg

Style (docs/readme-redesign-plan.md section 1): near-black background,
1px dark grey hairlines, thin wide sans-serif title, small uppercase
wide-tracked labels, one sparse orange accent (#f89028), square corners
(no rx/ry, miter joins). System font stack only: no remote fonts, no
scripts, no foreignObject, no animation. Sprites come from image/*.png,
downscaled and re-encoded with Pillow, embedded as base64.
"""
import base64
import io
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT_DIR = os.path.join(ROOT, "assets", "readme")

BG = "#0a0a0a"
LINE = "#2a2a2a"
TEXT = "#f2f2f2"
MUTED = "#8c8c8c"
ACCENT = "#f89028"
FONT = "Helvetica Neue, Helvetica, Arial, sans-serif"

SPRITES = [
    ("core-blue", "CORE"),
    ("builder-bot-orange", "BUILDER BOT"),
    ("harvester-blue", "HARVESTER"),
    ("conveyor-blue", "CONVEYOR"),
    ("gunner-blue", "GUNNER"),
]
SPRITE_PX = (96, 120)  # embedded pixel size (source sprites are 128x160 or 256x320)


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def text(x, y, s, size, fill=TEXT, weight=300, spacing=0, anchor="start"):
    return (f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" '
            f'font-weight="{weight}" letter-spacing="{spacing}" fill="{fill}" '
            f'text-anchor="{anchor}">{esc(s)}</text>')


def hline(x1, x2, y):
    return f'<line x1="{x1}" y1="{y}" x2="{x2}" y2="{y}" stroke="{LINE}" stroke-width="1"/>'


def vline(x, y1, y2):
    return f'<line x1="{x}" y1="{y1}" x2="{x}" y2="{y2}" stroke="{LINE}" stroke-width="1"/>'


def sprite_b64(name):
    im = Image.open(os.path.join(ROOT, "image", f"{name}.png")).convert("RGBA")
    im = im.resize(SPRITE_PX, Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, format="PNG", optimize=True)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def svg_open(w, h, label):
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="100%" viewBox="0 0 {w} {h}" '
        f'role="img" aria-label="{esc(label)}">',
        f'<rect x="0" y="0" width="{w}" height="{h}" fill="{BG}"/>',
        f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" fill="none" '
        f'stroke="{LINE}" stroke-width="1"/>',
    ]


def header():
    W, H = 1200, 420
    out = svg_open(W, H, "Florent Code League: judgment-agent bot and improvement loop")
    out.append(hline(0, W, 56.5))
    out.append(text(48, 35, "JUNTEGRAL / FLORENT-CODE-LEAGUE", 15, MUTED, 400, 3))
    out.append(text(1152, 35, "PYTHON BOTS · GRID MAPS · 10 MS PER UNIT", 15, MUTED, 400, 3, "end"))
    out.append(text(46, 152, "Florent Code League", 68, TEXT, 200, 4))
    out.append(f'<rect x="48" y="183" width="10" height="10" fill="{ACCENT}"/>')
    out.append(text(72, 194, "Judgment-agent bot, server-tested — a testbed for MIT Battlecode", 22, MUTED, 300, 1))
    top = 236
    out.append(hline(0, W, top + 0.5))
    cell = W / len(SPRITES)
    for i, (name, cap) in enumerate(SPRITES):
        x0 = i * cell
        if i:
            out.append(vline(round(x0) + 0.5, top, H))
        cx = x0 + cell / 2
        w, h = SPRITE_PX
        out.append(f'<image x="{cx - w / 2:.0f}" y="{top + 18}" width="{w}" height="{h}" '
                   f'href="data:image/png;base64,{sprite_b64(name)}"/>')
        out.append(text(round(cx), H - 22, cap, 15, MUTED, 400, 3, "middle"))
    out.append("</svg>")
    return "\n".join(out) + "\n"


def arrow_right(x, y):
    return f'<polygon points="{x},{y} {x - 8},{y - 5} {x - 8},{y + 5}" fill="{MUTED}"/>'


def arrow_up(x, y, fill=MUTED):
    return f'<polygon points="{x},{y} {x - 5},{y + 8} {x + 5},{y + 8}" fill="{fill}"/>'


def loop():
    W, H = 1200, 300
    steps = [
        ("DIAGNOSE", "read lost games"),
        ("CARD & ARGUMENT", "pick a card, argue"),
        ("IMPLEMENT", "one bot version"),
        ("SERVER TEST", "real opponents"),
        ("VERDICT", "rule written first"),
    ]
    out = svg_open(W, H, "Loop: diagnose, card and argument, implement, server test, verdict, back to the card")
    out.append(text(48, 44, "ONE TURN OF THE LOOP", 15, MUTED, 400, 3))
    out.append(hline(0, W, 64.5))
    n, gap, left = len(steps), 36, 48
    bw = (W - 2 * left - gap * (n - 1)) / n
    y0, bh = 96, 104
    xs = []
    for i, (label, sub) in enumerate(steps):
        x = left + i * (bw + gap)
        xs.append(x)
        out.append(f'<rect x="{x:.1f}" y="{y0 + 0.5}" width="{bw:.1f}" height="{bh}" fill="none" '
                   f'stroke="#3a3a3a" stroke-width="1"/>')
        out.append(text(round(x + 16), y0 + 30, f"0{i + 1}", 14, MUTED, 300, 2))
        out.append(text(round(x + 16), y0 + 62, label, 15, TEXT, 400, 1.5))
        out.append(text(round(x + 16), y0 + 88, sub, 15, MUTED, 300, 0.5))
        if i:
            ax0 = xs[i - 1] + bw
            ymid = y0 + bh / 2
            out.append(f'<line x1="{ax0:.1f}" y1="{ymid}" x2="{x - 2:.1f}" y2="{ymid}" '
                       f'stroke="{MUTED}" stroke-width="1"/>')
            out.append(arrow_right(round(x - 1), ymid))
    # return path: verdict bottom -> down -> left -> up into card & argument
    yb, yr = y0 + bh, y0 + bh + 44
    xv = xs[4] + bw / 2
    xc = xs[1] + bw / 2
    out.append(f'<polyline points="{xv:.1f},{yb} {xv:.1f},{yr} {xc:.1f},{yr} {xc:.1f},{yb + 10}" '
               f'fill="none" stroke="{MUTED}" stroke-width="1" stroke-linejoin="miter"/>')
    out.append(arrow_up(round(xc), yb + 1, ACCENT))
    out.append(text(round((xv + xc) / 2), yr + 28, "BACK TO THE CARD: HIT · MISS · OUT OF CONDITIONS",
                    14, MUTED, 400, 2.5, "middle"))
    out.append("</svg>")
    return "\n".join(out) + "\n"


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    for name, body in (("header.svg", header()), ("loop.svg", loop())):
        path = os.path.join(OUT_DIR, name)
        with open(path, "w", encoding="utf-8") as f:
            f.write(body)
        print(f"wrote {os.path.relpath(path, ROOT)} ({len(body.encode('utf-8'))} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
