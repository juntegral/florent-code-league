"""Text-grid view of a replay round (cheap, exact coordinates): one character per tile, plus the units and hurt
entities of the box as lines. Same state as render.py (render.Game).

  python3 -I tools/replay/textgrid.py REPLAY --round R [--rounds R1,R2] [--crop x0,y0,x1,y1] [--us A|B]

Characters (team A upper case, team B lower case; with --us the "us" team is lower case and marked in the header):
  terrain  . empty   # wall   $ titanium ore   % voltium ore   ~ pit
  core C   harvester H   spike P   sentinel T   gunner G   launcher L   barrier W   mine M   splitter S
  conveyor > < ^ v (team A) / ) ( ' , (team B: east, west, north, south)
  a builder standing on an empty or ore tile is shown as B / b; builders on buildings are only in the unit list."""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render import Game  # noqa: E402

TER = {"0": ".", "1": "#", "2": "$", "4": "%", "5": "~"}
KIND = {"core": "C", "harvester": "H", "spike": "P", "sentinel": "T", "gunner": "G", "launcher": "L",
        "barrier": "W", "mine": "M", "splitter": "S", "builder_bot": "B"}
CONV = {"A": {"east": ">", "west": "<", "north": "^", "south": "v"},
        "B": {"east": ")", "west": "(", "north": "'", "south": ","}}


def grid(g, r, box, lower):
    x0, y0, x1, y1 = box
    t = {}
    for y in range(y0, y1 + 1):
        rw = g.rows[y] if y < len(g.rows) else ""
        for x in range(x0, x1 + 1):
            t[(x, y)] = TER.get(rw[x] if x < len(rw) else "0", "?")
    ents = g.entities(r)
    bld = set()
    units, hurt, facing = [], [], []
    for e in sorted(ents, key=lambda e: e["kind"] == "builder_bot"):
        x, y, k, tm = e["x"], e["y"], e["kind"], e["team"]
        tiles = [(x + a, y + b) for a in (0, 1) for b in (0, 1)] if k == "core" else [(x, y)]
        inside = any(x0 <= tx <= x1 and y0 <= ty <= y1 for tx, ty in tiles)
        if not inside:
            continue
        if k == "conveyor":
            dr = (e["dir"] or "").lower()
            ch = CONV["A" if tm == "A" else "B"].get(dr, "+")
            if lower == "A":                      # --us A: swap so "us" uses the lower-case set
                ch = CONV["B" if tm == "A" else "A"].get(dr, "+")
        else:
            ch = KIND.get(k, "?")
            if (tm == lower) if lower else (tm == "B"):
                ch = ch.lower()
        if k == "builder_bot":
            units.append("%s(%d,%d)" % (ch, x, y) + ("" if e["hp"] >= e["max_hp"] else " hp%d" % e["hp"]))
            if (x, y) not in bld and (x, y) in t:
                t[(x, y)] = ch
            continue
        for tx, ty in tiles:
            if (tx, ty) in t:
                t[(tx, ty)] = ch
                bld.add((tx, ty))
        if e["hp"] < e["max_hp"]:
            hurt.append("%s(%d,%d) hp%d/%d" % (ch, x, y, e["hp"], e["max_hp"]))
        if k in ("sentinel", "gunner") and e.get("dir"):
            facing.append("%s(%d,%d) faces %s" % (ch, x, y, str(e["dir"]).lower()))
    return t, units, hurt, facing


VISION = {"core": 36, "builder_bot": 20, "gunner": 13, "sentinel": 32, "launcher": 26, "spike": 8}   # docs/florent-docs.md:1366-1370


def seen(g, r, team):
    """Tiles inside the vision radius of at least one unit of `team` this round (radius only; the core measures from its
    nearest tile). Buildings without a vision value in the rules table (harvester, conveyor, barrier, mine) see nothing."""
    out = set()
    for e in g.entities(r):
        if e["team"] != team or e["kind"] not in VISION:
            continue
        r2 = VISION[e["kind"]]
        src = [(e["x"] + a, e["y"] + b) for a in (0, 1) for b in (0, 1)] if e["kind"] == "core" else [(e["x"], e["y"])]
        for y in range(g.h):
            for x in range(g.w):
                if (x, y) not in out and any((x - sx) ** 2 + (y - sy) ** 2 <= r2 for sx, sy in src):
                    out.add((x, y))
    return out


def show(g, r, box, lower, fog=None):
    t, units, hurt, facing = grid(g, r, box, lower)
    if fog:
        vis = seen(g, r, fog)
        for k in list(t):
            if k not in vis:
                t[k] = "?"
        import re
        keep = lambda u: (lambda m: m is None or (int(m.group(1)), int(m.group(2))) in vis)(re.search(r"\((\d+),(\d+)\)", u))
        units = [u for u in units if keep(u)]
        hurt = [u for u in hurt if keep(u)]
        facing = [u for u in facing if keep(u)]
    x0, y0, x1, y1 = box
    row = g.d["rounds"][r]
    out = ["round %d" % r]
    for tm in ("A", "B"):
        p = row[tm]
        tag = " (us)" if lower and tm == lower else ""
        out.append("  %s%s Ti %d coll %d  ammo %d  units %d  core %d" % (tm, tag, p["titanium"], p["titanium_collected"],
                                                                      p["ammo"], p["units"], p["core_hp"]))
    out.append("      " + "".join(str(x // 10) if x % 10 == 0 else " " for x in range(x0, x1 + 1)))
    out.append("      " + "".join(str(x % 10) for x in range(x0, x1 + 1)))
    for y in range(y0, y1 + 1):
        out.append("  %3d " % y + "".join(t[(x, y)] for x in range(x0, x1 + 1)))
    out.append("  units: " + (" ".join(units) or "-"))
    out.append("  hurt:  " + (" ".join(hurt) or "-"))
    out.append("  facing: " + (" ".join(facing) or "-"))
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("replay")
    ap.add_argument("--round", type=int)
    ap.add_argument("--rounds")
    ap.add_argument("--crop")
    ap.add_argument("--us", choices=("A", "B"))
    ap.add_argument("--fog", choices=("A", "B"), help="hide (?) every tile outside that team's vision this round")
    a = ap.parse_args()
    g = Game(a.replay)
    box = [int(v) for v in a.crop.split(",")] if a.crop else [0, 0, g.w - 1, g.h - 1]
    box = [max(0, box[0]), max(0, box[1]), min(g.w - 1, box[2]), min(g.h - 1, box[3])]
    rounds = [int(s) for s in a.rounds.split(",")] if a.rounds else [a.round]
    print("\n\n".join(show(g, r, box, a.us, a.fog) for r in rounds))


if __name__ == "__main__":
    main()
