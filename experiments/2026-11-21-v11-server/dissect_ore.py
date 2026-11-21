#!/usr/bin/env python3
"""Ore beside our home in the six Big O dissect games (dissect_games.py): per game, the titanium (T) and voltium (V) ore
tiles within Chebyshev 8 of our core block, from the replay header (env digits: graphfeat.py ORE_TI "2", ORE_V "4"), and
who first put a harvester on each (team, round) from the place events; and on any distance, the nearest voltium ore and our
voltium harvesters (round, tile, Chebyshev to our core block). Replays through rr.open_game.
  python3 -I experiments/2026-11-21-v11-server/dissect_ore.py > dissect_ore.txt"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import games_v11  # noqa: E402,F401
import dissect_games  # noqa: E402
import rr  # noqa: E402


def cheb_block(p, c):
    return max(max(c[0] - p[0], 0, p[0] - (c[0] + 1)), max(c[1] - p[1], 0, p[1] - (c[1] + 1)))


for g in dissect_games.games():
    D = rr.decode.decode(rr.open_game(g), with_entities=True)
    h = D["header"]
    us = g["us"]
    core = next(c for c in h["cores"] if c["team"] == us)["pos"]
    harv = {}
    for e in D["events"]:
        if e[1] == "place" and e[4] == "harvester":
            harv.setdefault((e[5], e[6]), []).append(("us" if e[3] == us else "them", e[0]))
    out = []
    for y, row in enumerate(h["rows"]):
        for x, c in enumerate(row):
            if c in ("2", "4") and cheb_block((x, y), core) <= 8:
                hv = harv.get((x, y), [])
                out.append("%s(%d,%d) d%d first %s, placements us %d them %d" % (
                    "T" if c == "2" else "V", x, y, cheb_block((x, y), core), hv[0] if hv else None,
                    sum(1 for t, r in hv if t == "us"), sum(1 for t, r in hv if t == "them")))
    V = [(x, y) for y, row in enumerate(h["rows"]) for x, c in enumerate(row) if c == "4"]
    ourv = [(r, x, y, cheb_block((x, y), core)) for (x, y), hv in harv.items() if (x, y) in V for t, r in hv if t == "us"]
    print("%s %s %s seat %s core %s | nearest voltium ore d%d, our voltium harvesters %s" % (
        g["label"], g["map"], "W" if g["won"] else "L", us, tuple(core), min(cheb_block(v, core) for v in V), sorted(ourv)[:6]))
    for l in out:
        print("   " + l)
