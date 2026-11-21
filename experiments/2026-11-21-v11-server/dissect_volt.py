#!/usr/bin/env python3
"""For question (c) of the Big O dissect, written after the D3 and D6 timelines were read (an analysis count, not a
pre-registered detector): did the voltium line survive until stock 140? Per Big O game on hallands, tjorn, heimaey: the six
dissect games (dissect_games.py) and the band games of games_v11.games() (v11 = version 10, v10 = 9, v4d = 5; baselines
only, already read for earlier verdicts). From the cached per-round series (rr.cached_series): first round a voltium
harvester of ours is connected (conn_v >= 1), the first later round from which conn_v stays 0 for 20 rounds or more
("volt cut", None = never), stock 60, stock 140, PLACE, result. Replays through rr.open_game (cached series reused).
  python3 -I experiments/2026-11-21-v11-server/dissect_volt.py > dissect_volt.txt"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import games_v11  # noqa: E402
import dissect_games  # noqa: E402
import rr  # noqa: E402

MAPS = ("hallands", "tjorn", "heimaey")


def row(g):
    rr.open_game(g)
    s = rr.cached_series(g)
    ms = rr.milestones(s)
    R = s["rows"]
    cv = [o["us"]["conn_v"] for o in R]
    first = next((i for i, v in enumerate(cv) if v >= 1), None)
    cut = None
    if first is not None:
        for i in range(first, len(cv) - 20):
            if all(v == 0 for v in cv[i:i + 20]):
                cut = i
                break
    return first, cut, ms


def main():
    G = [dict(g, tag=g["label"]) for g in dissect_games.games()]
    G += [dict(g, tag=games_v11.NAME[g["version"]]) for g in games_v11.games()
          if g["opponent"] == "Big O" and g["map"] in MAPS]
    tot = {}
    for m in MAPS:
        print("==== %s" % m)
        for g in [g for g in G if g["map"] == m]:
            first, cut, ms = row(g)
            before = cut is not None and (ms["stock140"] is None or cut < ms["stock140"])
            print("  %-4s %s#%s seat %s %s r%-4d volt first r%-4s cut r%-5s stock60 %-5s stock140 %-5s PLACE %-5s | volt cut before stock140: %s" % (
                g["tag"], g["match_id"][:8], g["n"], g["us"], "W" if g["won"] else "L", ms["end"], first, cut, ms["stock60"],
                ms["stock140"], ms["place"], before))
            k = (m, before)
            t = tot.setdefault(k, [0, 0])
            t[0] += 1
            t[1] += 1 if g["won"] else 0
    for (m, b), (n, w) in sorted(tot.items()):
        print("TOTAL %-8s volt cut before stock140 %-5s games %2d wins %2d" % (m, b, n, w))


if __name__ == "__main__":
    main()
