#!/usr/bin/env python3
"""Review check 6 of docs/selection-argument-3.md (independent reviewer): where would turret.verify's first rung (gunner
clock run out -> a spike of ours opens, 5.1 item 2) have acted, in the games we won and by map? Replay stand-in, per enemy
sentinel/gunner/launcher target T that defend.py threats() lists (sentinel/gunner within r^2 50 of the core position, or
any enemy turret on the 8 neighbours of our conveyor/harvester/core tiles): a run of rounds in which no spike of ours is
on T's 8 neighbours, a gunner of ours is in line geometry with T (defend.py covered) and T took no damage (no damage event
on T: the stand-in for "HP not lower than seen before"). A run longer than the gunner clock (7 for a sentinel, 6 launcher,
5 gunner: 5.1 item 1) is an "opening": turret.verify would send a spike (paid by defend.py's ti >= spike cost + 20 only,
not by linedef._pay_ok). Same game lists and refusals as S3/calc3.py; combat maps.

  python3 -I experiments/2026-11-21-selection-3/review/rv6_won.py > experiments/2026-11-21-selection-3/review/rv6_won.txt
"""
import collections
import multiprocessing as mp
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import calc3  # noqa: E402
from calc3 import rr, games_v11, dissect_games  # noqa: E402
from calc3e import lined  # noqa: E402

CLOCK = {"sentinel": 7, "launcher": 6, "gunner": 5}


def one(g):
    if g["map"] in calc3.SEALED:
        raise SystemExit("sealed map")
    path = rr.open_game(g)
    s = rr.cached_series(g)
    R = s["rows"]
    N = len(R)
    us = g["us"]
    them = "B" if us == "A" else "A"
    core = tuple(s["cores"][us])
    ct = set((core[0] + a, core[1] + b) for a in (0, 1) for b in (0, 1))
    D = rr.decode.decode(path, with_entities=True)
    ev = collections.defaultdict(list)
    for e in D["events"]:
        ev[e[0]].append(e)
    mine = {}
    etur = {}
    myspk = {}
    mygun = {}
    run = collections.Counter()
    opened = set()
    opens = []
    for r in range(N):
        hit = set()
        for e in ev.get(r, []):
            k = e[1]
            if k == "place":
                _, _, bid, t, kind, x, y, h = e
                if t == us and kind in ("conveyor", "harvester"):
                    mine[(x, y)] = bid
                if t == us and kind == "spike":
                    myspk[bid] = (x, y)
                if t == us and kind == "gunner":
                    mygun[bid] = (x, y)
                if t == them and kind in CLOCK:
                    etur[bid] = (x, y, kind)
            elif k == "damage":
                hit.add(e[2])
            elif k == "remove":
                _, _, bid, t, kind, x, y = e
                if mine.get((x, y)) == bid:
                    del mine[(x, y)]
                myspk.pop(bid, None)
                mygun.pop(bid, None)
                etur.pop(bid, None)
        for bid, (x, y, kind) in etur.items():
            near = (x - core[0]) ** 2 + (y - core[1]) ** 2 <= 50 and kind in ("sentinel", "gunner")
            touch = any((x + dx, y + dy) in mine or (x + dx, y + dy) in ct for dx in (-1, 0, 1) for dy in (-1, 0, 1))
            spk = any(max(abs(q[0] - x), abs(q[1] - y)) <= 1 for q in myspk.values())
            gun = any(lined(q, (x, y)) for q in mygun.values())
            if (near or touch) and gun and not spk and bid not in hit:
                run[bid] += 1
                if run[bid] > CLOCK[kind] and bid not in opened:
                    opened.add(bid)
                    opens.append({"r": r, "kind": kind, "ti": R[r]["us"]["ti"], "phase": R[r]["phase"]})
            else:
                run[bid] = 0
    ms = rr.milestones(s)
    return {"tag": g["tag"], "opp": g["opponent"], "map": g["map"], "won": g["won"], "opens": opens, "fire": ms["fire"]}


def main():
    G = [dict(g, tag=games_v11.NAME[g["version"]]) for g in games_v11.games()]
    G += [dict(g, tag="v11d") for g in dissect_games.games()]
    G = [g for g in G if g["map"] != calc3.ECO]
    with mp.Pool(2) as p:
        O = p.map(one, G)
    for t in ("v11", "v10", "v4d"):
        S = [o for o in O if o["tag"] == t]
        for name, X in (("won", [o for o in S if o["won"]]), ("lost", [o for o in S if not o["won"]])):
            op = [x for o in X for x in o["opens"]]
            pre = [x for o in X for x in o["opens"] if o["fire"] is None or x["r"] < o["fire"]]
            print("%-4s %-4s games %3d | targets that would open a spike %3d in %2d games (before our FIRE: %3d) | by opponent %s" % (
                t, name, len(X), len(op), sum(1 for o in X if o["opens"]), len(pre),
                sorted(collections.Counter(o["opp"][:9] for o in X for x in o["opens"]).items())))
    print("\nby map (all versions): games, games with an opening, openings in won games")
    for m in sorted(set(o["map"] for o in O)):
        X = [o for o in O if o["map"] == m]
        print("  %-9s games %3d | with an opening %3d | openings in won games %3d" % (
            m, len(X), sum(1 for o in X if o["opens"]), sum(len(o["opens"]) for o in X if o["won"])))


if __name__ == "__main__":
    main()
