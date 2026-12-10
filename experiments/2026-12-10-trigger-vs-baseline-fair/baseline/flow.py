"""Delivery capacity of one team's belt network at one round (own check; graphfeat.py refuses without the sealed-map
list outside this folder).  python3 -I out/flow.py REPLAY TEAM ROUND

Rules (docs/florent-docs.md): harvester gives one stack (10) every 4 rounds to an adjacent accepting building (doc:1219,
1223); a conveyor holds one stack and moves it one tile a round (doc:1159, 1169), accepts from its 3 non-output sides
(doc:1167); a splitter accepts from the back only and outputs facing + two sides (doc:1183). So an inlet (belt tile whose
output is a core tile) carries at most 10 a round = 4 harvesters' output.
Prints: inlets with the harvesters whose stacks can reach them (upstream walk), harvesters next to the core, harvesters
with no path to the core, and the capacity bound sum(min(10, 2.5 n)) + 2.5 per core-adjacent harvester."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools", "replay"))
from render import Game  # noqa: E402

V = {"north": (0, -1), "east": (1, 0), "south": (0, 1), "west": (-1, 0)}
g = Game(sys.argv[1])
T = sys.argv[2]
R = int(sys.argv[3])
ents = g.entities(R)
core = [e for e in ents if e["kind"] == "core" and e["team"] == T][0]
foot = {(core["x"] + a, core["y"] + b) for a in (0, 1) for b in (0, 1)}
belt = {}
harv = []
for e in ents:
    if e["team"] != T:
        continue
    if e["kind"] in ("conveyor", "splitter"):
        belt[(e["x"], e["y"])] = (e["kind"], (e["dir"] or "").lower())
    elif e["kind"] == "harvester":
        harv.append((e["x"], e["y"]))


def outs(t):
    k, d = belt[t]
    if d not in V:
        return []
    dx, dy = V[d]
    o = [(t[0] + dx, t[1] + dy)]
    if k == "splitter":
        o += [(t[0] + dy, t[1] + dx), (t[0] - dy, t[1] - dx)]
    return o


def accepts(t, frm):
    """belt tile t accepts a stack coming from tile frm."""
    k, d = belt[t]
    if d not in V:
        return False
    dx, dy = V[d]
    if k == "splitter":
        return (frm[0], frm[1]) == (t[0] - dx, t[1] - dy)
    return (frm[0], frm[1]) != (t[0] + dx, t[1] + dy)


# reach: from each belt tile, the inlets it can reach
memo = {}


def reach(t, stack=()):
    if t in memo:
        return memo[t]
    if t in stack:
        return set()
    res = set()
    for o in outs(t):
        if o in foot:
            res.add(t)
        elif o in belt and accepts(o, t):
            res |= reach(o, stack + (t,))
    memo[t] = res
    return res


inl = {}
adj_core = []
dead = []
for h in harv:
    nb = [(h[0] + dx, h[1] + dy) for dx, dy in V.values()]
    if any(n in foot for n in nb):
        adj_core.append(h)
        continue
    rs = set()
    for n in nb:
        if n in belt and accepts(n, h):
            rs |= reach(n)
    if not rs:
        dead.append(h)
    for i in rs:
        inl.setdefault(i, []).append(h)
cap = sum(min(10.0, 2.5 * len(v)) for v in inl.values()) + 2.5 * len(adj_core)
print("round %d team %s core %s: harvesters %d, belts %d, inlets %d, core-adjacent harvesters %d, no path %d" % (
    R, T, (core["x"], core["y"]), len(harv), len(belt), len(inl), len(adj_core), len(dead)))
for i, hs in sorted(inl.items(), key=lambda kv: -len(kv[1])):
    print("  inlet %s feeds %2d harvesters -> bound %.1f/round" % (i, len(hs), min(10.0, 2.5 * len(hs))))
print("  no-path harvesters:", sorted(dead))
print("  capacity bound (harvesters only) %.1f/round; with all harvesters free-flowing it would be %.1f" % (
    cap, 2.5 * len(harv)))
