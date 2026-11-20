#!/usr/bin/env python3
"""Which of a team's harvesters feed its core at round R, and through which core entrance tile? (A3 number check)
  python3 -I chains.py REPLAY TEAM ROUND
A harvester feeds when one of its 4 neighbours is a conveyor of the team whose arrows lead to a core tile (entities alive
at ROUND from decode.py lifetimes; a conveyor's direction is the one it was placed with). Each entrance carries at most
10 Ti a round (one stack a round, docs; bots/v3 config line_cap 4 harvesters x 2.5)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode  # noqa: E402

P, T, R = sys.argv[1], sys.argv[2], int(sys.argv[3])
D = decode.decode(P, True)
alive = [lf for lf in D["lifetimes"] if lf["team"] == T and lf["born"] <= R and (lf["died"] is None or lf["died"] > R)]
core = [lf for lf in alive if lf["kind"] == "core"][0]
fp = {(core["x"] + a, core["y"] + b) for a in (0, 1) for b in (0, 1)}
conv = {(lf["x"], lf["y"]): lf["dir"] for lf in alive if lf["kind"] in ("conveyor", "splitter")}
STEP = {"north": (0, -1), "east": (1, 0), "south": (0, 1), "west": (-1, 0), "NORTH": (0, -1), "EAST": (1, 0), "SOUTH": (0, 1), "WEST": (-1, 0)}


def follow(t):
    seen = set()
    while t in conv and t not in seen:
        seen.add(t)
        d = STEP.get(str(conv[t]).split(".")[-1], None)
        if d is None:
            return None, len(seen)
        n = (t[0] + d[0], t[1] + d[1])
        if n in fp:
            return t, len(seen)
        t = n
    return None, len(seen)


harv = [(lf["x"], lf["y"]) for lf in alive if lf["kind"] == "harvester"]
per = {}
feeding = 0
for h in harv:
    best = None
    for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
        n = (h[0] + dx, h[1] + dy)
        if n in fp:
            best = ("core", 0)
        elif n in conv:
            e, ln = follow(n)
            if e is not None and (best is None or ln < best[1]):
                best = (e, ln)
    if best is not None:
        feeding += 1
        per.setdefault(best[0], []).append(h)
print("%s team %s r%d: harvesters %d, feeding %d, conveyors %d" % (os.path.basename(P)[:40], T, R, len(harv), feeding, len(conv)))
for e, hs in sorted(per.items(), key=lambda kv: -len(kv[1])):
    print("  entrance %s: %d harvesters (%.1f Ti/round offered, at most 10 through one conveyor entrance)" % (e, len(hs), 2.5 * len(hs)))
