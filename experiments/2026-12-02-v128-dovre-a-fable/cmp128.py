#!/usr/bin/env python3
"""v128: one dovre seat-A game (server or local) in the numbers of mechanism D (docs/fable-o1-losses-2026-12-01.md 1):
Ti collected (both) at r100/200/300/end, the enemy builders' tiles at sample rounds, enemy buildings born within
Chebyshev CH of my core block (2,2)-(3,3) from r150 (round, kind, tile, death), my builders within Chebyshev CH of my
core block per sample round, my core's first damage, my spikes / mines / builders near the core from r150.
  python3 -I cmp128.py REPLAY [SEAT=A] [CH=5] [R0=150] [R1=]"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode as D  # noqa: E402

rep = sys.argv[1]
seat = sys.argv[2] if len(sys.argv) > 2 else "A"
CH = int(sys.argv[3]) if len(sys.argv) > 3 else 5
R0 = int(sys.argv[4]) if len(sys.argv) > 4 else 150
d = D.decode(rep, with_entities=True)
T = d["result"]["turns"]
R1 = int(sys.argv[5]) if len(sys.argv) > 5 else T
o = "B" if seat == "A" else "A"
cores = {c["team"]: tuple(c["pos"]) for c in d["header"]["cores"]}
M = cores[seat]


def ch(x, y):
    return max(max(M[0] - x, x - M[0] - 1, 0), max(M[1] - y, y - M[1] - 1, 0))


def at(l, r):
    """a builder's tile at round r (None if not alive)."""
    if l["born"] > r or (l["died"] is not None and l["died"] <= r):
        return None
    p = (l["x"], l["y"])
    for rr, x, y in l.get("path", []):
        if rr > r:
            break
        p = (x, y)
    return p


print("result", d["result"].get("winner"), d["result"].get("win_condition"), "turns", T)
print("ti", seat, [d["rounds"][min(r, T - 1)][seat]["titanium_collected"] for r in (100, 200, 300, T - 1)],
      o, [d["rounds"][min(r, T - 1)][o]["titanium_collected"] for r in (100, 200, 300, T - 1)])
print("stock", seat, [d["rounds"][min(r, T - 1)][seat]["titanium"] for r in (150, 190, 200, 220, 250, 300)])
hp0 = d["rounds"][0][seat].get("core_hp")
hit = next((r for r, rr in enumerate(d["rounds"]) if rr[seat].get("core_hp", hp0) < hp0), None)
print("core hp0", hp0, "first damage", hit, "end hp", d["rounds"][T - 1][seat].get("core_hp"))
eb = [l for l in d["lifetimes"] if l["team"] == o and l["kind"] == "builder_bot"]
mb = [l for l in d["lifetimes"] if l["team"] == seat and l["kind"] == "builder_bot"]
print("enemy builders near (ch<=%d) from r%d:" % (CH + 3, R0))
for l in eb:
    first = None
    for r in range(max(R0, l["born"]), R1):
        p = at(l, r)
        if p and ch(*p) <= CH + 3:
            first = (r, p)
            break
    if first:
        print("  id", l["id"], "born", l["born"], "died", l["died"], "first near", first)
print("enemy buildings within ch<=%d born r>=%d:" % (CH, R0))
for l in d["lifetimes"]:
    if l["team"] == o and l["kind"] not in ("builder_bot", "core") and l["born"] >= R0 and l["born"] < R1 and \
            ch(l["x"], l["y"]) <= CH:
        print("  r%d %s (%d,%d) ch%d died %s" % (l["born"], l["kind"], l["x"], l["y"], ch(l["x"], l["y"]), l["died"]))
print("my buildings within ch<=%d born r>=%d (non-conveyor):" % (CH, R0))
for l in d["lifetimes"]:
    if l["team"] == seat and l["kind"] not in ("builder_bot", "core", "conveyor") and l["born"] >= R0 and \
            l["born"] < R1 and ch(l["x"], l["y"]) <= CH:
        print("  r%d %s (%d,%d) died %s" % (l["born"], l["kind"], l["x"], l["y"], l["died"]))
print("my builders born r>=%d:" % R0, [(l["id"], l["born"], (l["x"], l["y"]), l["died"]) for l in mb if l["born"] >= R0])
for r in range(R0, min(R1, T), 10):
    mine = [(l["id"], at(l, r)) for l in mb if at(l, r)]
    foe = [(l["id"], at(l, r)) for l in eb if at(l, r)]
    print("r%d my near %s | my far %d | foe near %s" % (
        r, [(i, p) for i, p in mine if ch(*p) <= CH], sum(1 for i, p in mine if ch(*p) > CH),
        [(i, p) for i, p in foe if ch(*p) <= CH + 3]))
