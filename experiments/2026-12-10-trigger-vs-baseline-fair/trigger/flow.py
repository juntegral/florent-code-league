"""Our flow at round R: for each core inlet (conveyor/splitter/harvester touching our core), the harvesters whose
stacks can reach it (harvester adjacent to a belt tile of that inlet's tree), and the ideal vs. cap rate.
Rates from docs/florent-docs.md: harvester 10 Ti / 4 rounds = 2.5/round (l.1223), conveyor holds 1 stack and moves it
one tile per round => an inlet delivers at most 10/round (l.1159, 1169). Also: measured delivery = d(titanium_collected)/dr
minus passive 2.5 over [R-50, R].
  python3 -I out/flow.py REPLAY --us A|B --round R"""
import argparse, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools", "replay"))
from render import Game
DV = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}
ap = argparse.ArgumentParser(); ap.add_argument("replay"); ap.add_argument("--us"); ap.add_argument("--round", type=int)
a = ap.parse_args()
g = Game(a.replay); R = a.round
ents = g.entities(R)
core = [e for e in ents if e["kind"] == "core" and e["team"] == a.us][0]
cset = {(core["x"] + i, core["y"] + j) for i in (0, 1) for j in (0, 1)}
belt = {}; harv = {}
for e in ents:
    if e["team"] != a.us: continue
    if e["kind"] in ("conveyor", "splitter"): belt[(e["x"], e["y"])] = e
    if e["kind"] == "harvester": harv[(e["x"], e["y"])] = e
def outs(t):
    e = belt[t]; dx, dy = DV[e["dir"]]
    if e["kind"] == "conveyor": return [(t[0] + dx, t[1] + dy)]
    return [(t[0] + dx, t[1] + dy), (t[0] + dy, t[1] + dx), (t[0] - dy, t[1] - dx)]
def accepts(src, t):
    """belt tile t accepts from neighbour src"""
    e = belt[t]; dx, dy = DV[e["dir"]]
    if e["kind"] == "conveyor": return (src[0] - t[0], src[1] - t[1]) != (dx, dy)
    return (src[0] - t[0], src[1] - t[1]) == (-dx, -dy)
# inlet of each belt tile: follow outputs to the core (conveyors: single path)
def reach(t, seen=None):
    seen = seen or set(); res = set()
    if t in seen: return res
    seen.add(t)
    for o in outs(t):
        if o in cset: res.add(t)
        elif o in belt and accepts(t, o): res |= reach(o, seen)
    return res
inl = {t: reach(t) for t in belt}
N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
per = {}; dead = 0; direct = 0
for h in harv:
    rs = set()
    for dx, dy in N4:
        n = (h[0] + dx, h[1] + dy)
        if n in cset: rs.add(("core", h)); direct += 1
        elif n in belt and accepts(h, n): rs |= {("belt", i) for i in inl[n]}
    if not rs: dead += 1
    for i in rs: per.setdefault(i, set()).add(h)
inlets = sorted(per.items(), key=lambda kv: -len(kv[1]))
ideal = cap = 0.0
for (k, i), hs in inlets:
    share = sum(1.0 / max(1, sum(1 for j in per if h in per[j])) for h in hs)  # a harvester splits round-robin
    ideal += 2.5 * share; c = min(10.0 if k == "belt" else 2.5 * share, 2.5 * share); cap += c
    print("  inlet %s %s: harvesters %d (share %.1f) -> supply %.1f/round, cap %s" % (k, i, len(hs), share, 2.5 * share, "10" if k == "belt" else "-"))
rd = g.d["rounds"]
dc = (rd[R][a.us]["titanium_collected"] - rd[R - 50][a.us]["titanium_collected"]) / 50.0 - 2.5
print("round %d us %s: harvesters %d, unconnected %d, inlets %d; supply %.1f/round, after inlet cap %.1f/round; measured delivery r%d-%d %.1f/round"
      % (R, a.us, len(harv), dead, len(inlets), ideal, cap, R - 50, R, dc))
