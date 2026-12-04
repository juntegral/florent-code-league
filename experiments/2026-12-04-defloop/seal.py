"""Our core inlets (the 8 tiles orthogonally beside the 2x2 core) held by enemy buildings, per game, r100-r500,
against our titanium income in those rounds.  python3 -I seal.py REPLAY..."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from decode import decode  # noqa: E402


def seat_of(p):
    b = os.path.basename(p)[:-4].split("_")
    return b[-1] if b[-1] in ("A", "B") else b[-3]


def inlets(core, w, h):
    cx, cy = core
    foot = {(cx + dx, cy + dy) for dx in (0, 1) for dy in (0, 1)}
    out = set()
    for (x, y) in foot:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (x + dx, y + dy)
            if q not in foot and 0 <= q[0] < w and 0 <= q[1] < h:
                out.add(q)
    return out


def main():
    for p in sys.argv[1:]:
        us = seat_of(p)
        them = "B" if us == "A" else "A"
        d = decode(p, with_entities=True)
        hd = d["header"]
        core = [tuple(c["pos"]) for c in hd["cores"] if c["team"] == us][0]
        w, h = hd["width"], hd["height"]
        rows = hd["rows"]
        inl = {q for q in inlets(core, w, h)}
        # walls in the map never feed: count only open inlets
        inl = {q for q in inl if str(rows[q[1]][q[0]]).lower() not in ("wall", "1")}
        held_rounds = []
        life = [l for l in d["lifetimes"] if l["team"] == them and l["kind"] not in ("builder_bot",) and (l["x"], l["y"]) in inl]
        n_all = 0
        n_most = 0
        first_all = None
        for r in range(100, min(500, len(d["rounds"]))):
            held = {(l["x"], l["y"]) for l in life if l["born"] <= r and (l["died"] is None or l["died"] > r)}
            if len(held) >= len(inl):
                n_all += 1
                if first_all is None:
                    first_all = r
            if len(held) >= len(inl) - 2:
                n_most += 1
        tc = [d["rounds"][r][us]["titanium_collected"] for r in (100, 200, 500) if r < len(d["rounds"])]
        kinds = sorted({l["kind"] for l in life})
        print("%-26s us=%s inlets=%d sealed_rounds(100-500)=%3d held6+=%3d first=%s kinds=%s Ti@100/200/500=%s win=%s" % (
            os.path.basename(p), us, len(inl), n_all, n_most, first_all, kinds, tc, d["result"].get("winner") == us))


main()
