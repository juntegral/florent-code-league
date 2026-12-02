"""Draw a Florent replay at a given round as a PNG (for an agent that reads images).

Usage: python3 -I tools/replay/render.py REPLAY --round R [--rounds R1,R2,...] --out PNG [--window W]

  --round R          one frame: the state after round R (decode.py's convention: turns[0..R] applied).
  --rounds R1,R2,..  strip mode: one frame per listed round, laid out as a grid in one image (one shared legend).
                     When given, --round is ignored (and may be left out).
  --window W         overlay the fire / damage / death / attack / heal / mine events of rounds R-W+1..R (default 5).
                     Older events are drawn fainter.
  --cell PX          tile size in pixels (default: chosen from the map size, at least 20 px).
  --cols N           strip mode: frames per row (default: ceil(sqrt(N)), capped so the grid fits in about 2600 px).

What is drawn (field meanings: tools/replay/schema.md):
  terrain   empty, wall, pit/void, titanium ore, voltium ore (Map.rows, TileRow.tiles 0/1/5/2/4).
  entities  core (2x2), harvester, conveyor (arrow = direction), splitter, barrier, spike, sentinel, gunner, launcher,
            mine, builder bot; team A blue, team B red; a health bar when hp < max_hp; turret facing as a tick.
  overlays  turret fire (line shooter -> target, ring at the target; a spike's from == to shot is a ring only),
            damage (amount summed over the window, a box at the damaged entity's tile), killed (X in the owner's
            colour: removed with hp <= 0), removed (grey X: removed with hp > 0, e.g. deconstructed), builder attack (dashed line),
            builder heal (green +), mine triggered (yellow star).
  header    round, result, and per team: titanium stored / collected, voltium stored / collected, ammo, units,
            buildings (decode.py's counting rule, schema.md last section), core hp, and counts by kind.

State comes from decode.decode(path, with_entities=True) (header, per-round team numbers, events, lifetimes) plus one
pass over decode.read_replay's raw turns for what decode() does not keep per round: hp after heals, and the direction
of an entity placed again under the same id. Standard library plus PIL only.
"""
import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from decode import DIRS, ENTITY_KINDS, decode, read_replay  # noqa: E402

from PIL import Image, ImageDraw, ImageFont  # noqa: E402

# ---------------------------------------------------------------- colours and fonts

TEAM = {"A": (35, 95, 215), "B": (215, 50, 40)}
TEAM_DARK = {"A": (15, 45, 120), "B": (120, 20, 15)}
TEAM_TINT = {"A": (200, 215, 245), "B": (245, 205, 200)}
TERRAIN = {"0": (246, 244, 238), "1": (72, 72, 78), "2": (232, 196, 92), "4": (120, 200, 105), "5": (12, 12, 20)}
TERRAIN_NAME = {"0": "empty", "1": "wall", "2": "titanium ore", "4": "voltium ore", "5": "pit / void"}
GRID = (205, 202, 192)
GRID5 = (150, 147, 140)
BG = (255, 255, 255)
INK = (20, 20, 20)
DMG = (255, 120, 0)
HEAL = (0, 160, 60)
MINE = (255, 220, 0)

DVEC = {"north": (0, -1), "northeast": (1, -1), "east": (1, 0), "southeast": (1, 1), "south": (0, 1),
        "southwest": (-1, 1), "west": (-1, 0), "northwest": (-1, -1)}

_FONT_FILES = ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
_fonts = {}


def font(size, bold=False):
    key = (size, bold)
    if key not in _fonts:
        path = _FONT_FILES[1 if bold else 0]
        try:
            _fonts[key] = ImageFont.truetype(path, size)
        except OSError:
            _fonts[key] = ImageFont.load_default(size=size)
    return _fonts[key]


def text_c(d, cx, cy, s, f, fill, stroke=0, stroke_fill=None):
    d.text((cx, cy), s, font=f, fill=fill, anchor="mm", stroke_width=stroke, stroke_fill=stroke_fill)


# ---------------------------------------------------------------- state

class Game:
    def __init__(self, path):
        self.path = path
        self.d = decode(path, with_entities=True)
        h = self.d["header"]
        self.w, self.h = h["width"], h["height"]
        self.rows = h["rows"]
        self.turns = self.d["result"]["turns"]
        self.life = {lf["id"]: lf for lf in self.d["lifetimes"]}
        self.ev = {}
        for e in self.d["events"]:
            self.ev.setdefault(e[0], []).append(e)
        self._snap = self._snapshots()

    def _snapshots(self):
        """Per round: id -> (hp, dir, x, y) of live entities, from the raw turns (same rules as decode.decode)."""
        rp = read_replay(self.path)
        live = {}
        for c in rp.get("map", {}).get("cores", []):
            p = c.get("position", {})
            live[c.get("id", 0)] = [500, None, p.get("x", 0), p.get("y", 0)]
        snaps = []
        self.removed_hp = {}   # id -> hp when removed
        for r, turn in enumerate(rp.get("turns", [])):
            for u in turn.get("updates", []):
                if "place_entity" in u:
                    e = u["place_entity"].get("entity", {})
                    kind = next((nm for f, nm in ENTITY_KINDS.items() if nm in e), None)
                    if kind is None:
                        continue
                    sub = e.get(kind, {})
                    dr = DIRS[sub.get("direction", 0)] if "direction" in sub else None
                    p = e.get("position", {})
                    live[e.get("id", 0)] = [e.get("hp", 0), dr, p.get("x", 0), p.get("y", 0)]
                elif "move_builder_bot" in u:
                    m = u["move_builder_bot"]
                    s = live.get(m.get("id", 0))
                    if s:
                        s[2], s[3] = m.get("to", {}).get("x", 0), m.get("to", {}).get("y", 0)
                elif "remove_entity" in u:
                    i = u["remove_entity"].get("id", 0)
                    s = live.pop(i, None)
                    if s:
                        self.removed_hp[(r, i)] = s[0]
                elif "update_hp" in u:
                    s = live.get(u["update_hp"].get("id", 0))
                    if s:
                        s[0] += u["update_hp"].get("delta", 0)
            snaps.append({i: tuple(s) for i, s in live.items()})
        return snaps

    def entities(self, r):
        out = []
        for i, (hp, dr, x, y) in self._snap[r].items():
            lf = self.life.get(i)
            if lf is None:
                continue
            out.append({"id": i, "team": lf["team"], "kind": lf["kind"], "x": x, "y": y, "hp": hp,
                        "max_hp": lf["max_hp"], "dir": dr})
        return out


# ---------------------------------------------------------------- drawing primitives

def arrow(d, cx, cy, vec, length, color, width):
    dx, dy = vec
    n = math.hypot(dx, dy) or 1
    ux, uy = dx / n, dy / n
    x0, y0 = cx - ux * length / 2, cy - uy * length / 2
    x1, y1 = cx + ux * length / 2, cy + uy * length / 2
    hl = length * 0.45
    px, py = -uy, ux
    tip = (x1, y1)
    bx, by = x1 - ux * hl, y1 - uy * hl
    d.line([(x0, y0), (bx, by)], fill=color, width=width)
    d.polygon([tip, (bx + px * hl * 0.6, by + py * hl * 0.6), (bx - px * hl * 0.6, by - py * hl * 0.6)], fill=color)


def draw_entity(d, e, x0, y0, c, has_building=False):
    """Draw one entity whose tile's top-left pixel is (x0, y0). Cores span 2x2 tiles."""
    t = e["team"]
    col, dark, tint = TEAM[t], TEAM_DARK[t], TEAM_TINT[t]
    k = e["kind"]
    cx, cy = x0 + c / 2, y0 + c / 2
    ins = max(2, int(c * 0.12))
    lf = font(max(9, int(c * 0.55)), bold=True)
    if k == "core":
        s = 2 * c
        d.rectangle([x0 + 1, y0 + 1, x0 + s - 2, y0 + s - 2], fill=col, outline=dark, width=max(3, c // 6))
        d.rectangle([x0 + c * 0.35, y0 + c * 0.35, x0 + s - c * 0.35, y0 + s - c * 0.35], outline=(255, 255, 255), width=2)
        text_c(d, x0 + c, y0 + c * 0.8, "CORE", font(max(9, int(c * 0.42)), True), (255, 255, 255))
        text_c(d, x0 + c, y0 + c * 1.3, str(e["hp"]), font(max(9, int(c * 0.42)), True), (255, 255, 255))
    elif k in ("conveyor", "splitter"):
        d.rectangle([x0 + 1, y0 + 1, x0 + c - 1, y0 + c - 1], fill=tint)
        vec = DVEC.get(e["dir"] or "", None)
        if vec:
            arrow(d, cx, cy, vec, c * 0.78, dark, max(2, c // 8))
        if k == "splitter":
            r = c * 0.18
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col, outline=(255, 255, 255))
    elif k == "harvester":
        d.rounded_rectangle([x0 + ins, y0 + ins, x0 + c - ins, y0 + c - ins], radius=c * 0.2, fill=col, outline=dark,
                            width=2)
        text_c(d, cx, cy, "H", lf, (255, 255, 255))
    elif k == "barrier":
        a0, a1 = ins, c - ins
        d.rectangle([x0 + a0, y0 + a0, x0 + a1, y0 + a1], fill=dark)
        for f in (1 / 3, 2 / 3):   # a "#" grid inside the square: brick-wall look
            q = a0 + (a1 - a0) * f
            d.line([(x0 + q, y0 + a0), (x0 + q, y0 + a1)], fill=col, width=max(1, c // 12))
            d.line([(x0 + a0, y0 + q), (x0 + a1, y0 + q)], fill=col, width=max(1, c // 12))
    elif k == "spike":
        d.polygon([(cx, y0 + ins), (x0 + c - ins, y0 + c - ins), (x0 + ins, y0 + c - ins)], fill=col, outline=dark)
        text_c(d, cx, cy + c * 0.12, "^", font(max(9, int(c * 0.4)), True), (255, 255, 255))
    elif k in ("sentinel", "gunner", "launcher"):
        letter = {"sentinel": "S", "gunner": "G", "launcher": "L"}[k]
        if k == "launcher":
            r = c / 2 - ins
            pts = [(cx + r * math.cos(math.pi / 8 + i * math.pi / 4), cy + r * math.sin(math.pi / 8 + i * math.pi / 4))
                   for i in range(8)]
            d.polygon(pts, fill=col, outline=dark)
        else:
            d.rectangle([x0 + ins, y0 + ins, x0 + c - ins, y0 + c - ins], fill=col, outline=dark, width=2)
        vec = DVEC.get(e["dir"] or "", None)
        if vec:
            n = math.hypot(*vec)
            ux, uy = vec[0] / n, vec[1] / n
            d.line([(cx + ux * c * 0.2, cy + uy * c * 0.2), (cx + ux * c * 0.55, cy + uy * c * 0.55)], fill=INK,
                   width=max(2, c // 7))
        text_c(d, cx, cy, letter, lf, (255, 255, 255))
    elif k == "mine":
        r = c * 0.3
        d.polygon([(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)], fill=(255, 255, 255), outline=col,
                  width=max(2, c // 8))
        text_c(d, cx, cy, "m", font(max(8, int(c * 0.35)), True), dark)
    elif k == "builder_bot":
        if has_building:
            r = c * 0.3
            bx, by = x0 + c - r, y0 + r
        else:
            r = c * 0.36
            bx, by = cx, cy
        d.ellipse([bx - r, by - r, bx + r, by + r], fill=col, outline=(255, 255, 255), width=2)
        d.ellipse([bx - r - 1, by - r - 1, bx + r + 1, by + r + 1], outline=INK, width=1)
        text_c(d, bx, by, "b", font(max(8, int(r * 1.3)), True), (255, 255, 255))
    if k != "core" and e["max_hp"] and e["hp"] < e["max_hp"]:
        frac = max(0.0, min(1.0, e["hp"] / e["max_hp"]))
        bh = max(3, c // 7)
        d.rectangle([x0 + 1, y0 + c - bh - 1, x0 + c - 1, y0 + c - 1], fill=(40, 40, 40))
        d.rectangle([x0 + 1, y0 + c - bh - 1, x0 + 1 + (c - 2) * frac, y0 + c - 1], fill=(60, 220, 60))
    if k == "core" and e["max_hp"] and e["hp"] < e["max_hp"]:
        frac = max(0.0, min(1.0, e["hp"] / e["max_hp"]))
        bh = max(4, c // 5)
        s = 2 * c
        d.rectangle([x0 + 3, y0 + s - bh - 3, x0 + s - 3, y0 + s - 3], fill=(40, 40, 40))
        d.rectangle([x0 + 3, y0 + s - bh - 3, x0 + 3 + (s - 6) * frac, y0 + s - 3], fill=(60, 220, 60))


def star(d, cx, cy, r, fill, outline):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=fill, outline=outline)


def dashed(d, p0, p1, color, width, dash):
    x0, y0 = p0
    x1, y1 = p1
    n = math.hypot(x1 - x0, y1 - y0)
    if n == 0:
        return
    k = int(n // dash)
    for i in range(0, k + 1, 2):
        a, b = i * dash / n, min(1.0, (i + 1) * dash / n)
        d.line([(x0 + (x1 - x0) * a, y0 + (y1 - y0) * a), (x0 + (x1 - x0) * b, y0 + (y1 - y0) * b)], fill=color,
               width=width)


# ---------------------------------------------------------------- frame

def frame(g, r, window, c):
    """One frame image: header + map with coordinate margins."""
    W, H = g.w, g.h
    mx, my = int(c * 1.1), int(c * 1.0)        # left / top coordinate margins
    hdr = int(c * 3.6) + 6
    fw = mx + W * c + int(c * 0.6)
    fh = hdr + my + H * c + int(c * 0.6)
    fw = max(fw, 21 * c + 40)
    img = Image.new("RGB", (fw, fh), BG)
    d = ImageDraw.Draw(img)
    ox, oy = mx, hdr + my

    # header
    row = g.d["rounds"][r]
    res = g.d["result"]
    lo = max(0, r - window + 1)
    hf = font(max(11, int(c * 0.62)), True)
    sf = font(max(10, int(c * 0.52)))
    win = res["winner"]
    tail = ("result: %s wins by %s after %d rounds" % (win, res["win_condition"], res["turns"])) if win else \
        ("result: no winner (%s), %d rounds" % (res["win_condition"], res["turns"]))
    d.text((6, 4), "Round %d of %d   (overlay window: rounds %d-%d)" % (r, res["turns"] - 1, lo, r), font=hf, fill=INK)
    d.text((6, 4 + int(c * 0.78)), tail, font=sf, fill=(90, 90, 90))
    for j, tm in enumerate(("A", "B")):
        p = row[tm]
        kc = p["kinds"]
        kinds = " ".join("%s%d" % (ab, kc.get(k, 0)) for k, ab in
                         (("builder_bot", "bot"), ("harvester", "harv"), ("conveyor", "conv"), ("splitter", "split"),
                          ("barrier", "barr"), ("mine", "mine"), ("spike", "spk"), ("gunner", "gun"),
                          ("sentinel", "sent"), ("launcher", "laun")) if kc.get(k, 0))
        line = ("%s  Ti %d (coll %d)  V %d (coll %d)  ammo %d  units %d  bldg %d  core %d" %
                (tm, p["titanium"], p["titanium_collected"], p["voltium"], p["voltium_collected"], p["ammo"],
                 p["units"], p["buildings"], p["core_hp"]))
        yy = 4 + int(c * (1.5 + j * 1.0))
        d.rectangle([6, yy + 2, 6 + int(c * 0.5), yy + 2 + int(c * 0.5)], fill=TEAM[tm])
        d.text((10 + int(c * 0.6), yy), line, font=font(max(10, int(c * 0.52)), True), fill=TEAM_DARK[tm])
        d.text((10 + int(c * 0.6), yy + int(c * 0.55)), kinds, font=font(max(9, int(c * 0.42))), fill=TEAM_DARK[tm])

    # terrain
    for y in range(H):
        rw = g.rows[y] if y < len(g.rows) else ""
        for x in range(W):
            t = rw[x] if x < len(rw) else "0"
            x0, y0 = ox + x * c, oy + y * c
            d.rectangle([x0, y0, x0 + c, y0 + c], fill=TERRAIN.get(t, (255, 0, 255)))
            if t == "5":
                d.line([(x0, y0 + c), (x0 + c, y0)], fill=(60, 60, 80), width=1)
    for x in range(W + 1):
        d.line([(ox + x * c, oy), (ox + x * c, oy + H * c)], fill=GRID5 if x % 5 == 0 else GRID, width=1)
    for y in range(H + 1):
        d.line([(ox, oy + y * c), (ox + W * c, oy + y * c)], fill=GRID5 if y % 5 == 0 else GRID, width=1)
    cf = font(max(8, int(c * 0.40)))
    cfb = font(max(8, int(c * 0.40)), True)
    for x in range(W):
        text_c(d, ox + x * c + c / 2, oy - my / 2, str(x), cfb if x % 5 == 0 else cf, INK if x % 5 == 0 else (110,) * 3)
    for y in range(H):
        text_c(d, ox - mx / 2, oy + y * c + c / 2, str(y), cfb if y % 5 == 0 else cf, INK if y % 5 == 0 else (110,) * 3)

    # entities: buildings first, builder bots on top
    ents = g.entities(r)
    occupied = {(e["x"], e["y"]) for e in ents if e["kind"] not in ("builder_bot",)}
    for e in ents:
        if e["kind"] == "core":
            for ddx in (0, 1):
                for ddy in (0, 1):
                    occupied.add((e["x"] + ddx, e["y"] + ddy))
    for e in sorted(ents, key=lambda e: (e["kind"] == "builder_bot", e["kind"] != "core")):
        draw_entity(d, e, ox + e["x"] * c, oy + e["y"] * c, c, has_building=(e["x"], e["y"]) in occupied)

    # overlays
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)

    def ctr(x, y):
        return ox + x * c + c / 2, oy + y * c + c / 2

    dmg_sum = {}
    marks = []
    for rr in range(lo, r + 1):
        age = r - rr
        a = int(255 * (1.0 - 0.6 * age / max(1, window)))
        for e in g.ev.get(rr, []):
            kind = e[1]
            if kind == "fire":
                tm, fx, fy, tx, ty = e[2], e[4], e[5], e[6], e[7]
                colr = TEAM_DARK.get(tm, INK) + (a,)
                p0, p1 = ctr(fx, fy), ctr(tx, ty)
                if (fx, fy) != (tx, ty):
                    od.line([p0, p1], fill=(255, 255, 255, a), width=max(4, c // 4))
                    od.line([p0, p1], fill=colr, width=max(2, c // 8))
                rad = c * 0.42
                od.ellipse([p1[0] - rad, p1[1] - rad, p1[0] + rad, p1[1] + rad], outline=colr, width=max(2, c // 8))
            elif kind == "damage":
                key = (e[5], e[6])
                dmg_sum[key] = dmg_sum.get(key, 0) - e[7]
            elif kind == "remove":
                hp = g.removed_hp.get((rr, e[2]), 1)
                marks.append(("killed" if hp <= 0 else "removed", e[5], e[6], a, e[4], e[3]))
            elif kind == "attack":
                p0, p1 = ctr(e[4], e[5]), ctr(e[6], e[7])
                dashed(od, p0, p1, TEAM_DARK[e[3]] + (a,), max(2, c // 8), max(3, c // 4))
                rad = c * 0.3
                od.rectangle([p1[0] - rad, p1[1] - rad, p1[0] + rad, p1[1] + rad], outline=TEAM_DARK[e[3]] + (a,),
                             width=2)
            elif kind == "heal":
                px, py = ctr(e[6], e[7])
                s = c * 0.3
                od.line([(px - s, py), (px + s, py)], fill=HEAL + (a,), width=max(3, c // 6))
                od.line([(px, py - s), (px, py + s)], fill=HEAL + (a,), width=max(3, c // 6))
            elif kind == "mine":
                px, py = ctr(e[4], e[5])
                star(od, px, py, c * 0.5, MINE + (a,), INK + (a,))
    for (what, x, y, a, k, tm) in marks:
        x0, y0 = ox + x * c, oy + y * c
        s = 2 * c if k == "core" else c
        if what == "killed":
            od.line([(x0 + 2, y0 + 2), (x0 + s - 2, y0 + s - 2)], fill=(255, 255, 255, a), width=max(5, c // 4))
            od.line([(x0 + 2, y0 + s - 2), (x0 + s - 2, y0 + 2)], fill=(255, 255, 255, a), width=max(5, c // 4))
            od.line([(x0 + 2, y0 + 2), (x0 + s - 2, y0 + s - 2)], fill=TEAM_DARK[tm] + (a,), width=max(3, c // 7))
            od.line([(x0 + 2, y0 + s - 2), (x0 + s - 2, y0 + 2)], fill=TEAM_DARK[tm] + (a,), width=max(3, c // 7))
        else:
            od.line([(x0 + 3, y0 + 3), (x0 + s - 3, y0 + s - 3)], fill=(120, 120, 120, a), width=2)
            od.line([(x0 + 3, y0 + s - 3), (x0 + s - 3, y0 + 3)], fill=(120, 120, 120, a), width=2)
    img = Image.alpha_composite(img.convert("RGBA"), ov)
    d = ImageDraw.Draw(img)
    df = font(max(9, int(c * 0.42)), True)
    for (x, y), v in dmg_sum.items():
        s = "-%d" % v
        x0, y0 = ox + x * c, oy + y * c
        bb = d.textbbox((x0 + 2, y0 + 1), s, font=df)
        d.rectangle([bb[0] - 2, bb[1] - 1, bb[2] + 2, bb[3] + 1], fill=DMG, outline=INK)
        d.text((x0 + 2, y0 + 1), s, font=df, fill=INK)
    return img.convert("RGB")


# ---------------------------------------------------------------- legend

LEGEND_ENT = [("core", "core (2x2, hp shown)"), ("harvester", "harvester"), ("conveyor", "conveyor (arrow = direction)"),
              ("splitter", "splitter"), ("barrier", "barrier"), ("spike", "spike"),
              ("sentinel", "sentinel (tick = facing)"), ("gunner", "gunner (tick = facing)"), ("launcher", "launcher"),
              ("mine", "mine"), ("builder_bot", "builder bot (corner if on a building)")]


def legend_items():
    items = [("team", "A", "team A"), ("team", "B", "team B")]
    for t in ("0", "1", "5", "2", "4"):
        items.append(("terrain", t, TERRAIN_NAME[t]))
    for k, lab in LEGEND_ENT:
        items.append(("ent", k, lab))
    items += [("ov", "fire", "turret fire: line -> ring at target"), ("ov", "dmg", "damage taken in window (sum, tile's top-left)"),
              ("ov", "killed", "killed: X in the owner's colour (hp <= 0)"), ("ov", "removed", "removed with hp > 0"),
              ("ov", "attack", "builder attack (dashed)"), ("ov", "heal", "builder heal"),
              ("ov", "mine", "mine triggered"), ("ov", "hp", "health bar (hp < max)")]
    return items


def draw_legend_item(d, img, it, x, y, c):
    kind, key, label = it
    x0, y0 = x, y
    if kind == "team":
        d.rectangle([x0 + 2, y0 + 2, x0 + c - 2, y0 + c - 2], fill=TEAM[key])
    elif kind == "terrain":
        d.rectangle([x0, y0, x0 + c, y0 + c], fill=TERRAIN[key], outline=GRID5)
    elif kind == "ent":
        if key == "core":
            sub = Image.new("RGB", (2 * c, 2 * c), BG)
            draw_entity(ImageDraw.Draw(sub), {"team": "A", "kind": "core", "hp": 500, "max_hp": 500, "dir": None},
                        0, 0, c)
            img.paste(sub.resize((c, c)), (int(x0), int(y0)))
        else:
            e = {"team": "A", "kind": key, "hp": 1, "max_hp": 1, "dir": "east" if key in
                 ("conveyor", "splitter", "sentinel", "gunner") else None}
            draw_entity(d, e, x0, y0, c)
    elif kind == "ov":
        cx, cy = x0 + c / 2, y0 + c / 2
        if key == "fire":
            d.line([(x0, cy), (x0 + c * 0.7, cy)], fill=TEAM_DARK["A"], width=max(2, c // 8))
            d.ellipse([x0 + c * 0.6, cy - c * 0.25, x0 + c, cy + c * 0.25], outline=TEAM_DARK["A"], width=2)
        elif key == "dmg":
            df = font(max(9, int(c * 0.42)), True)
            bb = d.textbbox((x0 + 2, y0 + 1), "-8", font=df)
            d.rectangle([bb[0] - 2, bb[1] - 1, bb[2] + 2, bb[3] + 1], fill=DMG, outline=INK)
            d.text((x0 + 2, y0 + 1), "-8", font=df, fill=INK)
        elif key == "killed":
            d.line([(x0 + 2, y0 + 2), (x0 + c - 2, y0 + c - 2)], fill=TEAM_DARK["B"], width=max(3, c // 7))
            d.line([(x0 + 2, y0 + c - 2), (x0 + c - 2, y0 + 2)], fill=TEAM_DARK["B"], width=max(3, c // 7))
        elif key == "removed":
            d.line([(x0 + 3, y0 + 3), (x0 + c - 3, y0 + c - 3)], fill=(120, 120, 120), width=2)
            d.line([(x0 + 3, y0 + c - 3), (x0 + c - 3, y0 + 3)], fill=(120, 120, 120), width=2)
        elif key == "attack":
            dashed(d, (x0, cy), (x0 + c, cy), TEAM_DARK["B"], max(2, c // 8), max(3, c // 5))
        elif key == "heal":
            s = c * 0.3
            d.line([(cx - s, cy), (cx + s, cy)], fill=HEAL, width=max(3, c // 6))
            d.line([(cx, cy - s), (cx, cy + s)], fill=HEAL, width=max(3, c // 6))
        elif key == "mine":
            star(d, cx, cy, c * 0.45, MINE, INK)
        elif key == "hp":
            bh = max(3, c // 7)
            d.rectangle([x0 + 1, y0 + c - bh - 1, x0 + c - 1, y0 + c - 1], fill=(40, 40, 40))
            d.rectangle([x0 + 1, y0 + c - bh - 1, x0 + c * 0.45, y0 + c - 1], fill=(60, 220, 60))
    d.text((x0 + c + 8, y0 + c / 2), label, font=font(max(10, int(c * 0.5))), fill=INK, anchor="lm")


def legend(c, ncols=1, title=True):
    items = legend_items()
    c = max(18, c)
    rowh = c + 6
    colw = int(c * 13)
    nrows = math.ceil(len(items) / ncols)
    th = int(c * 1.2) if title else 0
    img = Image.new("RGB", (ncols * colw + 12, th + nrows * rowh + 10), BG)
    d = ImageDraw.Draw(img)
    if title:
        d.text((8, 4), "Legend", font=font(max(11, int(c * 0.6)), True), fill=INK)
    for i, it in enumerate(items):
        col, rw = divmod(i, nrows)
        draw_legend_item(d, img, it, 8 + col * colw, th + 4 + rw * rowh, c)
    return img


# ---------------------------------------------------------------- main

def auto_cell(w, h):
    return max(20, min(36, 1150 // max(1, w), 800 // max(1, h)))


def check_round(g, r):
    if not 0 <= r < g.turns:
        sys.exit("round %d is out of range: this replay has rounds 0..%d" % (r, g.turns - 1))



def _refuse_holdout(path):
    """Never render sealed-map games or held-out games (docs/reasoning-depth.md 6-12, ops/process_losses.py rules)."""
    import json as _j, os as _o
    root = _o.path.dirname(_o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))))
    base = _o.path.basename(path)
    mid = base.split("_game_")[0] if "_game_" in base else None
    try:
        sealed = set(_j.load(open(_o.path.join(root, "harness", "pool_split.json")))["split"]["score"])
    except (OSError, ValueError, KeyError):
        raise SystemExit("render: cannot read the sealed map list; refusing")
    if not mid:
        return
    info_p = _o.path.join(root, "ops", "cache", "match_info", mid + ".json")
    hold = set()
    try:
        for line in open(_o.path.join(root, "ops", "challenges.jsonl")):
            r = _j.loads(line)
            if r.get("set") == "top5_holdout" and r.get("match_id"):
                hold.add(r["match_id"])
    except OSError:
        pass
    if mid in hold:
        raise SystemExit("render: refused, %s is a held-out (top5_holdout) match" % mid[:8])
    if _o.path.isfile(info_p):
        d = _j.load(open(info_p))
        n = int(base.split("_game_")[1].split(".")[0])
        g = [x for x in d.get("games", []) if x.get("gameNumber") == n]
        if g and g[0].get("mapName") in sealed:
            raise SystemExit("render: refused, sealed scoring map")
        top = set()
        try:
            for e in _j.load(open(_o.path.join(root, "ops", "gauntlets.json")))["sets"]["top5"]["entries"]:
                top.add(e["team_id"])
        except (OSError, ValueError, KeyError):
            pass
        m = d.get("match", {})
        if g and g[0].get("mapName") in ("lofoten", "samso", "inari") and (m.get("teamAId") in top or m.get("teamBId") in top):
            raise SystemExit("render: refused, held-out map against a top-five team")
        # every held-out set (tools/replay/holdout.py): band_holdout, band_b, ...
        import sys as _s
        _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))
        import holdout as _h
        H = _h.Holdout(root)
        mp = g[0].get("mapName") if g else None
        for tid in (m.get("teamAId"), m.get("teamBId")):
            w = H.why(mid, mp, tid)
            if w:
                raise SystemExit("render: refused, " + w)

def _crop(img, g, c, box):
    """--crop: keep the header, the coordinate label strips and the map tiles x0..x1, y0..y1 of a frame()."""
    if not box:
        return img
    x0, y0, x1, y1 = [int(v) for v in box.split(",")]
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(g.w - 1, x1), min(g.h - 1, y1)
    mx, my = int(c * 1.1), int(c * 1.0)
    hdr = int(c * 3.6) + 6
    ox, oy = mx, hdr + my
    mw, mh = (x1 - x0 + 1) * c, (y1 - y0 + 1) * c
    hw = min(img.width, max(mx + mw, 21 * c))       # header text needs about 21 cells of width
    out = Image.new("RGB", (max(hw, mx + mw), hdr + my + mh), BG)
    out.paste(img.crop((0, 0, hw, hdr)), (0, 0))                                         # header
    out.paste(img.crop((ox + x0 * c, hdr, ox + (x1 + 1) * c, oy)), (mx, hdr))            # top labels
    out.paste(img.crop((0, oy + y0 * c, mx, oy + (y1 + 1) * c)), (0, oy))                # left labels
    out.paste(img.crop((ox + x0 * c, oy + y0 * c, ox + (x1 + 1) * c, oy + (y1 + 1) * c)), (mx, oy))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("replay")
    ap.add_argument("--round", type=int)
    ap.add_argument("--rounds", help="comma-separated rounds: strip mode (grid of frames in one image)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--window", type=int, default=5)
    ap.add_argument("--cell", type=int)
    ap.add_argument("--cols", type=int)
    ap.add_argument("--crop", help="x0,y0,x1,y1 (tiles, inclusive): draw only this box (header and coordinate labels kept)")
    ap.add_argument("--nolegend", action="store_true", help="leave the legend out (smaller image)")
    a = ap.parse_args()
    _refuse_holdout(a.replay if hasattr(a, 'replay') else a.REPLAY)
    if a.round is None and not a.rounds:
        ap.error("give --round R or --rounds R1,R2,...")
    if a.window < 1:
        ap.error("--window must be at least 1")
    g = Game(a.replay)
    c = a.cell or auto_cell(g.w, g.h)
    if a.rounds:
        rounds = [int(s) for s in a.rounds.split(",") if s.strip()]
        for r in rounds:
            check_round(g, r)
        frames = [_crop(frame(g, r, a.window, c), g, c, a.crop) for r in rounds]
        fw = max(f.width for f in frames)
        fh = max(f.height for f in frames)
        gap = 10
        cols = a.cols or max(1, min(math.ceil(math.sqrt(len(frames))), 2600 // (fw + gap)))
        nrows = math.ceil(len(frames) / cols)
        gw = cols * (fw + gap) + gap
        lg = legend(c, ncols=max(1, min(4, gw // (c * 13 + 12)))) if not a.nolegend else Image.new("RGB", (1, 1), BG)
        out = Image.new("RGB", (max(gw, lg.width), nrows * (fh + gap) + gap + lg.height), (170, 170, 170))
        for i, f in enumerate(frames):
            rr, cc = divmod(i, cols)
            out.paste(f, (gap + cc * (fw + gap), gap + rr * (fh + gap)))
        out.paste(lg, (0, nrows * (fh + gap) + gap))
    else:
        check_round(g, a.round)
        f = _crop(frame(g, a.round, a.window, c), g, c, a.crop)
        lg = legend(c) if not a.nolegend else Image.new("RGB", (1, 1), BG)
        top = int(c * 3.6) + 6
        out = Image.new("RGB", (f.width + lg.width, max(f.height, top + lg.height)), BG)
        out.paste(f, (0, 0))
        out.paste(lg, (f.width, top))
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    out.save(a.out)
    print("wrote %s (%dx%d px, cell %d px, map %dx%d)" % (a.out, out.width, out.height, c, g.w, g.h))


if __name__ == "__main__":
    main()
