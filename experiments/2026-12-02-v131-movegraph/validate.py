#!/usr/bin/env python3
"""v131: the movement graph (tools/movegraph.py) against replays (docs/build-v131-movegraph-2026-12-02.md 3).

Usage: python3 -I validate.py MAP=REPLAY [MAP=REPLAY ...] [--upto R] [--detail]

For every builder born by round R (default 60), both teams: its birth tile and round b, then each tile it is first seen
on at round r with j throws so far (a step of more than one tile = a throw). The graph's prediction for that tile is the
fewest rounds from the birth tile with at most j hops, pred = layers(birth)[j][tile]; the builder is first seen there at
b + pred at the earliest. A sighting earlier than that (obs < pred) breaks the model (a lower bound). Counted:
  landings  the tiles a throw put it on (the hop-chain test): obs - pred per landing
  walk      every other first sighting
and the runtime table check: the same with the spawn-ring source (mgraph table c0 / c1, the core of the builder's team)
for builders born on round 0-1 on the ring (obs - b >= table value must hold).
  steps     for walk-only sightings (no throw yet): the moves made so far - the graph's walk distance (0 = a shortest
            path; the rounds spent standing to build are left out, so this tests the walk edges themselves)
Output: per replay a line per throwing builder (birth, landings: round / tile / obs-pred) and the totals of obs - pred
(0 = on the graph's fastest time; 1 = one round late; <0 = model broken)."""
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "bots", "v15"))
import decode as D  # noqa: E402
import movegraph as M  # noqa: E402
import mgraph  # noqa: E402

INF = 10 ** 9


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    upto = int(sys.argv[sys.argv.index("--upto") + 1]) if "--upto" in sys.argv else 60
    if "--upto" in sys.argv:
        args = [a for a in args if a != str(upto)]
    detail = "--detail" in sys.argv
    tot_land, tot_walk, tot_ring, tot_steps = Counter(), Counter(), Counter(), Counter()
    graphs = {}
    for arg in args:
        name, rep = arg.split("=", 1)
        if name not in graphs:
            g = M.Grid(name)
            graphs[name] = (g, g.hops())
        g, hop = graphs[name]
        d = D.decode(rep, with_entities=True)
        h = d["header"]
        assert (h["width"], h["height"]) == (g.W, g.H), (h["width"], h["height"], g.W, g.H)
        cores = {c["team"]: tuple(c["pos"]) for c in h["cores"]}
        W = g.W
        cache = {}
        land_here = Counter()
        print("== %s %s cores %s" % (name, os.path.basename(rep), cores))
        for lt in sorted(d["lifetimes"], key=lambda x: x["born"]):
            if lt["kind"] != "builder_bot" or lt["born"] > upto:
                continue
            b = lt["born"]
            s = lt["y"] * W + lt["x"]
            if s not in cache:
                cache[s] = M.layers(g, hop, [s])
            lay = cache[s]
            path = [(b, lt["x"], lt["y"])] + [tuple(p) for p in lt.get("path", []) if p[0] <= b + 80]
            seen = {s}
            j = 0
            steps = 0
            lands = []
            ci = g.cores.index(cores[lt["team"]])
            for (r0, x0, y0), (r1, x1, y1) in zip(path, path[1:]):
                t = y1 * W + x1
                jump = abs(x1 - x0) + abs(y1 - y0) > 1
                if jump:
                    j += 1
                steps += 1
                if t in seen:
                    continue
                seen.add(t)
                if not g.ok[t]:
                    continue
                k = min(j, M.K)
                pred = lay[k][t]
                if pred >= INF:
                    lands.append("r%d (%d,%d) UNREACH" % (r1, x1, y1))
                    continue
                diff = (r1 - b) - pred
                if jump:
                    tot_land[diff] += 1
                    land_here[diff] += 1
                    lands.append("r%d (%d,%d) j%d %+d" % (r1, x1, y1, j, diff))
                else:
                    tot_walk[min(diff, 9)] += 1
                    if j == 0:
                        tot_steps[min(steps - pred, 9) if steps >= pred else "BROKEN"] += 1
                if b <= 1:
                    rv = mgraph.reach(name, "c%d" % ci, (x1, y1), k)
                    if rv is not None:
                        tot_ring[min((r1 - b) - rv, 9) if (r1 - b) >= rv else "BROKEN"] += 1
            if lands and (detail or j):
                print("  %s b%d (%d,%d): %s" % (lt["team"], b, lt["x"], lt["y"], "; ".join(lands)))
        print("  landings obs-pred here: %s" % dict(sorted(land_here.items())))
    print("TOTAL landings obs-pred: %s" % dict(sorted(tot_land.items())))
    print("TOTAL walk first-sightings obs-pred (9 = 9+): %s" % dict(sorted(tot_walk.items(), key=lambda x: str(x[0]))))
    print("TOTAL walk-only sightings, moves made - walk distance (0 = it walked a shortest path; BROKEN = shorter than "
          "the graph): %s" % dict(sorted(tot_steps.items(), key=lambda x: str(x[0]))))
    print("TOTAL ring-table check (obs - table; BROKEN = earlier than table): %s" % dict(
        sorted(tot_ring.items(), key=lambda x: str(x[0]))))


if __name__ == "__main__":
    main()
