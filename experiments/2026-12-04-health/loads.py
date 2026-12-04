"""Harvesters per core inlet (true state from the replay): each Ti/Voltium harvester of TEAM is counted on every inlet that
a conveyor beside it leads to (following arrows; splitters followed forward only). Shows the load spread: an inlet takes
one stack (10) a round, a harvester gives 2.5, so loads over 4 waste harvesters and loads under 4 leave room.
  python3 loads.py REPLAY TEAM R"""
import collections
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
from render import Game  # noqa: E402

DV = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}
g = Game(sys.argv[1])
tm = sys.argv[2]
r = int(sys.argv[3])
ents = g.entities(r)
core = [tuple(c["pos"]) for c in g.d["header"]["cores"] if c["team"] == tm][0]
foot = {(core[0] + a, core[1] + b) for a in (0, 1) for b in (0, 1)}
conv = {(e["x"], e["y"]): e["dir"] for e in ents if e["team"] == tm and e["kind"] == "conveyor" and e["dir"] in DV}
harv = [(e["x"], e["y"]) for e in ents if e["team"] == tm and e["kind"] == "harvester"]


def inlet_of(t):
    seen = set()
    while t in conv and t not in seen:
        seen.add(t)
        dx, dy = DV[conv[t]]
        n = (t[0] + dx, t[1] + dy)
        if n in foot:
            return t
        t = n
    return None


load = collections.Counter()
direct = 0
dead = 0
for h in harv:
    ins = set()
    core_adj = False
    for dx, dy in DV.values():
        v = (h[0] + dx, h[1] + dy)
        if v in foot:
            core_adj = True
        elif v in conv:
            dd = DV[conv[v]]
            if (v[0] + dd[0], v[1] + dd[1]) == h:
                continue
            i = inlet_of(v)
            if i is not None:
                ins.add(i)
    if core_adj:
        direct += 1
    for i in ins:
        load[i] += 1.0 / len(ins)
    if not ins and not core_adj:
        dead += 1
rr = g.d["rounds"]
inc = (rr[r][tm]["titanium_collected"] - rr[max(0, r - 50)][tm]["titanium_collected"]) / 50.0
cap = sum(min(10.0, 2.5 * v) for v in load.values()) + 2.5 * direct
print("r%d %s: %d harvesters (direct to core %d, unlinked %d), inlets fed %d, loads %s | capacity-limited max %.1f/r, "
      "measured %.1f/r" % (r, tm, len(harv), direct, dead, len(load),
                           " ".join("%d,%d:%.1f" % (k[0], k[1], v) for k, v in sorted(load.items(), key=lambda x: -x[1])),
                           cap, inc))
