#!/usr/bin/env python3
"""One game, the opponent's side up to round N: each enemy builder (born, death round and tile, how: mine event on its
tile = mine, else the killer kinds firing at it), the enemy's non-conveyor builds on my half with round, and my launchers
/ spikes built by N.  python3 -I raiders.py REPLAY OUR_SEAT [N]"""
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "tools", "replay"))
import decode as D  # noqa: E402

p, us = sys.argv[1], sys.argv[2]
N = int(sys.argv[3]) if len(sys.argv) > 3 else 60
th = "B" if us == "A" else "A"
d = D.decode(p, with_entities=True)
cores = {c["team"]: tuple(c["pos"]) for c in d["header"]["cores"]}
C, E = cores[us], cores[th]
shots = defaultdict(set)
for e in d["events"]:
    if e[1] == "fire":
        shots[(e[0], e[6], e[7])].add(e[3])
    elif e[1] == "mine":
        shots[(e[0], e[4], e[5])].add("mine")
    elif e[1] == "attack":
        shots[(e[0], e[6], e[7])].add("builder_attack")


def half(x, y):
    return abs(x - C[0]) + abs(y - C[1]) < abs(x - E[0]) + abs(y - E[1])


out = []
for l in d["lifetimes"]:
    if l["team"] == th and l["kind"] == "builder_bot" and l["born"] <= N:
        dd = l["died"]
        how = ""
        if dd is not None:
            how = "/".join(sorted(shots.get((dd, l["last_x"], l["last_y"]), set()) |
                                  shots.get((dd - 1, l["last_x"], l["last_y"]), set()))) or "?"
        out.append("  foe builder r%d (%d,%d) -> %s" % (l["born"], l["x"], l["y"],
                                                       "alive" if dd is None else "died r%d (%d,%d) %s" % (
                                                           dd, l["last_x"], l["last_y"], how)))
print("\n".join(sorted(out)))
fb = sorted((l["born"], l["kind"], l["x"], l["y"], l["died"]) for l in d["lifetimes"] if l["team"] == th and
            l["kind"] not in ("builder_bot", "conveyor", "core") and l["born"] <= N and half(l["x"], l["y"]))
print("  foe builds on my half:", ", ".join("r%d %s(%d,%d)%s" % (b, k[:4], x, y, "" if dd is None else "x%d" % dd)
                                         for b, k, x, y, dd in fb))
mb = sorted((l["born"], l["kind"], l["x"], l["y"], l["died"]) for l in d["lifetimes"] if l["team"] == us and
            l["kind"] in ("launcher", "spike", "harvester") and l["born"] <= N)
print("  my launchers/spikes/harvesters:", ", ".join("r%d %s(%d,%d)%s" % (b, k[:4], x, y, "" if dd is None else "x%d" % dd)
                                                    for b, k, x, y, dd in mb))
