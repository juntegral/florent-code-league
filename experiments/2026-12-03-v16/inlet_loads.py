"""Harvester load per core inlet at one round: each own conveyor/splitter is followed downstream to the core (the
inlet = last tile before the core); each harvester's share is split over its orthogonally adjacent own conveyors/
splitters/core (round-robin output, docs/florent-docs.md 1223). Splitters count all three outputs (front, left, right)
evenly. Question (2026-12-03): on inari v115 has 40 harvesters and 8 inlets but 60 Ti/round, Clankers 32 harvesters and
77/round; are our loads uneven (inlets above 4 harvesters waste, below 4 idle)?
  python3 -I inlet_loads.py REPLAY TEAM ROUND"""
import collections
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
from render import Game  # noqa: E402

DV = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}
LEFT = {"north": "west", "west": "south", "south": "east", "east": "north"}
RIGHT = {v: k for k, v in LEFT.items()}


def loads(g, team, r):
    core = [c for c in g.d["header"]["cores"] if c["team"] == team][0]["pos"]
    ctiles = {(core[0] + i, core[1] + j) for i in (0, 1) for j in (0, 1)}
    pieces = {}
    for i, (hp, d, x, y) in g._snap[r].items():
        L = g.life.get(i)
        if L and L["team"] == team:
            pieces[(x, y)] = (L["kind"], d)

    memo = {}

    def sink(t, depth=0):
        """dict inlet -> share for one stack entering tile t"""
        if t in memo:
            return memo[t]
        memo[t] = {}
        k, d = pieces.get(t, (None, None))
        out = collections.Counter()
        if depth > 400 or k not in ("conveyor", "splitter") or d not in DV:
            return out
        outs = [d] if k == "conveyor" else [d, LEFT[d], RIGHT[d]]
        ok = []
        for o in outs:
            dx, dy = DV[o]
            n = (t[0] + dx, t[1] + dy)
            if n in ctiles:
                ok.append(("core", t))
            elif pieces.get(n, (None,))[0] in ("conveyor", "splitter"):
                ok.append(("t", n))
        for kind, n in ok:
            if kind == "core":
                out[n] += 1 / len(ok)
            else:
                for a, v in sink(n, depth + 1).items():
                    out[a] += v / len(ok)
        memo[t] = out
        return out

    inl = collections.Counter()
    lost = 0.0
    nh = 0
    for t, (k, d) in pieces.items():
        if k != "harvester":
            continue
        nh += 1
        adj = [(t[0] + dx, t[1] + dy) for dx, dy in DV.values()]
        rec = [a for a in adj if a in ctiles or pieces.get(a, (None,))[0] in ("conveyor", "splitter")]
        if not rec:
            lost += 1
            continue
        for a in rec:
            if a in ctiles:
                inl[t] += 1 / len(rec)
                continue
            s = sink(a)
            if not s:
                lost += 1 / len(rec)
            for i, v in s.items():
                inl[i] += v / len(rec)
    return nh, inl, lost


if __name__ == "__main__":
    g = Game(sys.argv[1])
    nh, inl, lost = loads(g, sys.argv[2], int(sys.argv[3]))
    v = sorted(inl.values(), reverse=True)
    print("harvesters %d  inlets %d  loads %s  dead-end %.1f  effective(min 4) %.1f -> %.0f Ti/round" % (
        nh, len(v), " ".join("%.1f" % x for x in v), lost, sum(min(4, x) for x in v), 2.5 * sum(min(4, x) for x in v)))
