"""Harvesters per core inlet (how many harvesters' titanium shares one way into the core) and the conveyor length of
the shared part, per team at r200 / r400: what load the top teams put on one inlet. Our chain planner joins any linked
conveyor whose inlet carries fewer than 4 harvesters (bots/v16/nav.py chain_field), which leaves 1.5-3 inlets
(core_inlets.py) against 4-8 for the top teams.
Forward walk: a harvester gives to an adjacent own conveyor / splitter not facing it; a conveyor gives to the tile it
faces; a splitter gives to each adjacent own conveyor / splitter / core not facing it. A harvester counts for the first
core inlet its walk reaches (breadth first).
  python3 inlet_load.py --study DIR --ours 'GLOB' DIR"""
import collections
import os
import sys
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "../../tools/replay"))
from render import Game  # noqa: E402
from cut_recovery import games  # noqa: E402

STEP = {"north": (0, -1), "east": (1, 0), "south": (0, 1), "west": (-1, 0)}
N4 = list(STEP.values())
RS = (200, 400)


def loads(g, r, side, core):
    ct = {(core[0] + a, core[1] + b) for a in (0, 1) for b in (0, 1)}
    piece = {}
    harv = []
    for i, (hp, dr, x, y) in g._snap[r].items():
        lf = g.life.get(i)
        if not lf or lf["team"] != side:
            continue
        if lf["kind"] in ("conveyor", "splitter"):
            piece[(x, y)] = (lf["kind"], dr)
        elif lf["kind"] == "harvester":
            harv.append((x, y))

    def faces(t, u):
        k, dr = piece[t]
        s = STEP.get(dr)
        return k == "conveyor" and s is not None and (t[0] + s[0], t[1] + s[1]) == u

    def nxt(t):
        k, dr = piece[t]
        if k == "conveyor":
            s = STEP.get(dr)
            return [(t[0] + s[0], t[1] + s[1])] if s else []
        out = []
        for dx, dy in N4:
            u = (t[0] + dx, t[1] + dy)
            if u in ct or (u in piece and not faces(u, t)):
                out.append(u)
        return out
    per = collections.Counter()
    linked = 0
    for h in harv:
        if any((h[0] + dx, h[1] + dy) in ct for dx, dy in N4):
            per[("direct", h)] += 1
            linked += 1
            continue
        dq = deque()
        seen = set()
        for dx, dy in N4:
            u = (h[0] + dx, h[1] + dy)
            if u in piece and not faces(u, h):
                dq.append(u)
                seen.add(u)
        hit = None
        while dq and hit is None:
            t = dq.popleft()
            for u in nxt(t):
                if u in ct:
                    hit = t
                    break
                if u in piece and u not in seen:
                    seen.add(u)
                    dq.append(u)
        if hit is not None:
            per[hit] += 1
            linked += 1
    return per, linked, len(harv)


def main():
    agg = collections.defaultdict(lambda: collections.defaultdict(list))
    for p, na, nb, mp in games(sys.argv[1:]):
        g = Game(p)
        core = {c["team"]: tuple(c["pos"]) for c in g.d["header"]["cores"]}
        n = len(g._snap)
        for side, name in (("A", na), ("B", nb)):
            for r in RS:
                if r < n:
                    per, linked, nh = loads(g, r, side, core[side])
                    agg[name][r].append((per, linked, nh))
    for r in RS:
        print("r%d  team: harvesters linked/all, inlets in use, harvesters per inlet (share of linked harvesters on inlets "
              "carrying 1 / 2 / 3-4 / 5+)" % r)
        for name, d in sorted(agg.items(), key=lambda kv: -len(kv[1][200])):
            rows = d[r]
            if not rows:
                continue
            L = sum(x[1] for x in rows)
            H = sum(x[2] for x in rows)
            inl = sum(len([k for k in x[0] if k[0] != "direct"]) for x in rows)
            b = [0, 0, 0, 0]
            for per, _, _ in rows:
                for k, v in per.items():
                    i = 0 if v == 1 else 1 if v == 2 else 2 if v <= 4 else 3
                    b[i] += v
            tot = max(1, sum(b))
            print("  %-16s n %3d  linked %5.1f / %5.1f  inlets %4.1f  per inlet: %3d%% %3d%% %3d%% %3d%%" % (
                name[:16], len(rows), L / len(rows), H / len(rows), inl / len(rows),
                *(100 * x // tot for x in b)))


if __name__ == "__main__":
    main()
