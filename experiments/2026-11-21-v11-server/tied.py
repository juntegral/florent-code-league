#!/usr/bin/env python3
"""H2 of bigo_deep_expect.md (gate.reserve2's remote keep ties more builders): per Big O combat game, over rounds 0-300 (or
the end), our builder-rounds alive, builder-rounds with a heal (heal events by our builders on our line tiles), rounds with
two or more of our builders healing the same tile, and the rounds with >= 2 R_THREAT status-1 reporters holding the same
tile (store slots 12/13; the replay keeps the last report of a round, so a lower bound). v11 (version 10), v10 (9), v4d (5).
  python3 -I experiments/2026-11-21-v11-server/tied.py > tied.txt"""
import multiprocessing as mp
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import games_v11  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-21-v10-local"))
import rr  # noqa: E402
import scene  # noqa: E402

R = 300


def one(g):
    path = rr.open_game(g)
    us = g["us"]
    D = rr.decode.decode(path, with_entities=True)
    st = scene.store_series(rr.decode.read_replay(path), us)
    N = min(R, len(D["rounds"]))
    alive = sum(D["rounds"][r][us]["kinds"].get("builder_bot", 0) for r in range(N))
    heals = {}
    for e in D["events"]:
        if e[1] == "heal" and e[3] == us and e[0] < N:
            heals.setdefault(e[0], {}).setdefault((e[6], e[7]), set()).add(e[2])
    hb = sum(len(set().union(*v.values())) for v in heals.values())
    two = sum(1 for v in heals.values() if any(len(s) >= 2 for s in v.values()))
    hold = {}
    last = {12: None, 13: None}
    multi = 0
    for r in range(N):
        for sl in (12, 13):
            v = st[r][sl]
            if v != last[sl] and (v >> 31) & 1 and (v >> 12) & 15 == 6:
                xy = (v & 63, (v >> 6) & 63)
                s = hold.setdefault(xy, set())
                (s.add if ((v >> 22) & 7) == 1 else s.discard)((v >> 16) & 63)
            last[sl] = v
        if any(len(s) >= 2 for s in hold.values()):
            multi += 1
    return g, alive, hb, two, multi


def main():
    G = [g for g in games_v11.games() if g["opponent"] == "Big O" and g["map"] != "oresund"]
    with mp.Pool(2) as pool:
        res = pool.map(one, G, chunksize=1)
    tot = {}
    for g, a, hb, two, multi in sorted(res, key=lambda x: (x[0]["map"], -x[0]["version"])):
        n = games_v11.NAME[g["version"]]
        print("%-8s %s %s %s builder-rounds %4d, healing %4d (%.2f), rounds with >= 2 healers on one tile %3d, rounds with >= 2 "
              "reporters holding one tile %3d" % (g["map"], n, g["match_id"][:8], "W" if g["won"] else "L", a, hb, hb / float(a), two, multi))
        t = tot.setdefault(n, [0, 0, 0, 0, 0])
        for i, v in enumerate((1, a, hb, two, multi)):
            t[i] += v
    for n, t in tot.items():
        print("TOTAL %s games %d: healing share %.3f, >=2 healers rounds per game %.1f, >=2 holders rounds per game %.1f" % (
            n, t[0], t[2] / float(t[1]), t[3] / float(t[0]), t[4] / float(t[0])))


if __name__ == "__main__":
    main()
