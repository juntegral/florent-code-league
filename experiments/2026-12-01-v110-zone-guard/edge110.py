"""The user's distance-edge inequality on a replay (docs/build-v110-zone-guard-2026-12-01.md 3.1).
  python3 -I edge110.py US REPLAY [REPLAY ...]        US = our seat (A / B) in every replay given
Per round, from the board (graphfeat.iter_states): intruders = enemy builders within r^2 100 of our core's top-left and on
our side (Manhattan to our core + 2 <= to theirs, the same rule as zguard._ctx); critical tiles = free walkable tiles
Chebyshev 1 of our harvesters and of our conveyors / splitters within Chebyshev 3 of our core block; threatened = critical
within Manhattan 6 of an intruder; gap = min over our builders of max over threatened t of (|us - t|_1 - dE(t)).
gap > 0 = the inequality is broken (no builder of ours is as near as the intruder to every threatened tile).
Prints per replay: map, rounds with an intruder, rounds with gap > 0 (and gap >= 3), the first such round, and the enemy
spikes / turrets / launchers / barriers built on a critical tile or beside one (Chebyshev 1) on a round when gap > 0 vs
when gap <= 0."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import graphfeat as G  # noqa: E402

MULTI = [0]      # rounds with two or more intruders each nearest to some threatened tile (summed over calls)
HARM = ("spike", "sentinel", "gunner", "launcher", "barrier")


def man(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def one(us, path):
    th = "B" if us == "A" else "A"
    seen = set()
    n_in = n_bad = n_bad3 = 0
    first = None
    built_bad = built_ok = 0
    mapname = os.path.basename(path)
    for st in G.iter_states(path):
        if st.core[us] is None or st.core[th] is None:
            continue
        c = (st.core[us]["x"], st.core[us]["y"])
        ec = (st.core[th]["x"], st.core[th]["y"])
        foes = [(e["x"], e["y"]) for e in st.bots[th]
                if (e["x"] - c[0]) ** 2 + (e["y"] - c[1]) ** 2 <= 100 and man((e["x"], e["y"]), c) + 2 <= man((e["x"], e["y"]), ec)]
        new = [e for e in st.ents if e["team"] == th and e["kind"] in HARM and e["id"] not in seen]
        for e in st.ents:
            seen.add(e["id"])
        if not foes:
            continue
        crit = set()
        for (x, y), e in st.bld.items():
            if e["team"] != us or e["kind"] not in ("harvester", "conveyor", "splitter"):
                continue
            if e["kind"] != "harvester":
                dx = 0 if c[0] <= x <= c[0] + 1 else min(abs(x - c[0]), abs(x - c[0] - 1))
                dy = 0 if c[1] <= y <= c[1] + 1 else min(abs(y - c[1]), abs(y - c[1] - 1))
                if max(dx, dy) > 3:
                    continue
            for ddx in (-1, 0, 1):
                for ddy in (-1, 0, 1):
                    q = (x + ddx, y + ddy)
                    if (ddx or ddy) and st.walkable(*q) and q not in st.bld:
                        crit.add(q)
        dE = {}
        for t in crit:
            d = min(man(f, t) for f in foes)
            if d <= 6:
                dE[t] = d
        if not dE:
            continue
        n_in += 1
        owners = set(min(foes, key=lambda f: man(f, t)) for t in dE)
        MULTI[0] += len(owners) >= 2
        mine = [(e["x"], e["y"]) for e in st.bots[us]]
        gap = min((max(man(p, t) - d for t, d in dE.items()) for p in mine), default=99)
        bad = gap > 0
        n_bad += bad
        n_bad3 += gap >= 3
        if bad and first is None:
            first = st.r
        for e in new:
            if any(max(abs(e["x"] - t[0]), abs(e["y"] - t[1])) <= 1 for t in crit):
                if bad:
                    built_bad += 1
                else:
                    built_ok += 1
    return mapname, n_in, n_bad, n_bad3, first, built_bad, built_ok


def main():
    us = sys.argv[1]
    print("replay rounds_with_intruder gap>0 gap>=3 first_gap>0 enemy_harm_builds_near_critical(gap>0 / gap<=0)")
    for p in sys.argv[2:]:
        m, n_in, n_bad, n_bad3, first, bb, bo = one(us, p)
        print("%s %d %d %d %s %d / %d" % (m, n_in, n_bad, n_bad3, first, bb, bo))


if __name__ == "__main__":
    main()
