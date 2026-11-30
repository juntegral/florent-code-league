#!/usr/bin/env python3
"""Builds the TFX test opponents (tfx_main.py) for the close-core maps: one upload-shaped folder per (map, TF seat) under
OUT, from a base bot folder (made by experiments/2026-11-29-v37/mkup.py). Scratch only, never uploaded.
  python3 -I mkproxy.py OUT BASEFOLDER [fallback 0|1] [hold 0|1]

SPOTS: TF's first core-hitting sentinel per map and TF seat, from TF core-kill wins on the replays of
experiments/2026-11-29-map-plans/games_index.jsonl (held-out games refused; decoded by tools/replay/decode.py; the
scratch script is reproduced in the build note): tile, facing (the line reaches a tile of the enemy core), round placed.
  tjorn  B (7,10) SW r9 (4 games) | A (14,10) SE r9 (2)
  fano   B (9,4) W r40 (2)        | A (8,9) SE r9 (1; then (11,6) S r20)
  heimaey B (9,5) W r41-44 (2)    | A (21,19) N (r149, 1)
  senja  B (18,9) N r26 (3)       | A (22,25) NW r63 (1, vs Clankers)
  samso  B (8,1) SW r44 (2)       | A (17,16) SE r50 (1, vs Clankers)"""
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "mapgen"))
import mapcodec  # noqa: E402
from mapid_build import board  # noqa: E402

MAPS = "/home/user/florent-code-league/maps"
CORES = {"tjorn": ((3, 13), (17, 13)), "fano": ((3, 3), (11, 11)), "heimaey": ((3, 5), (21, 13)),
         "senja": ((18, 3), (18, 21)), "samso": ((3, 5), (21, 19)), "lofoten": ((1, 1), (25, 25))}
HOLD = {("tjorn", "A"): 12, ("tjorn", "B"): 12, ("fano", "A"): 12, ("fano", "B"): 43, ("heimaey", "A"): 45,
        ("heimaey", "B"): 45, ("senja", "A"): 30, ("senja", "B"): 29, ("samso", "A"): 47, ("samso", "B"): 47, ("lofoten", "A"): 0, ("lofoten", "B"): 0}
SPOTS = {("tjorn", "B"): ((7, 10), "SOUTHWEST"), ("tjorn", "A"): ((14, 10), "SOUTHEAST"),
         ("fano", "B"): ((9, 4), "WEST"), ("fano", "A"): ((8, 9), "SOUTHEAST"),
         ("heimaey", "B"): ((9, 5), "WEST"), ("heimaey", "A"): ((21, 19), "NORTH"),
         ("senja", "B"): ((18, 9), "NORTH"), ("senja", "A"): ((22, 25), "NORTHWEST"),
         ("samso", "B"): ((8, 1), "SOUTHWEST"), ("samso", "A"): ((17, 16), "SOUTHEAST"),
         ("lofoten", "A"): ((23, 22), "SOUTHEAST"), ("lofoten", "B"): ((2, 4), "NORTH")}
# v68: TF's later sentinel tiles in our server losses (losses.py / timeline.py; the other seat mirrors where only one seat
# was seen: fano point (15-x, 15-y), tjorn x -> 21-x, lofoten (27-x, 27-y)). Tried in order after S dies.
SL = {("fano", "A"): ((11, 6), (15, 7), (13, 11), (14, 15), (11, 15), (7, 12)),
      ("fano", "B"): ((4, 9), (3, 8), (0, 8), (2, 4), (4, 0), (8, 3)),
      ("tjorn", "A"): ((18, 8), (21, 9), (12, 9), (17, 8), (21, 14)),
      ("tjorn", "B"): ((3, 8), (0, 9), (9, 9), (4, 8), (0, 14)),
      ("lofoten", "A"): ((22, 23), (21, 24)), ("lofoten", "B"): ((5, 4), (6, 3))}
HERE = os.path.dirname(os.path.abspath(__file__))
out, base = sys.argv[1], sys.argv[2]
fb = (sys.argv[3] != "0") if len(sys.argv) > 3 else True
hold = len(sys.argv) > 4 and sys.argv[4] == "1"
for (m, seat), (S, D) in sorted(SPOTS.items()):
    if m not in ("fano", "tjorn", "lofoten"):
        continue
    dst = os.path.join(out, "tfx%s%s_%s%s" % ("" if fb else "n", "h" if hold else "", m, seat))
    if os.path.isdir(dst):
        shutil.rmtree(dst)
    shutil.copytree(base, dst)
    os.rename(os.path.join(dst, "main.py"), os.path.join(dst, "real_main.py"))
    shutil.copy(os.path.join(HERE, "tfx68_main.py"), os.path.join(dst, "main.py"))
    enemy = CORES[m][0] if seat == "B" else CORES[m][1]
    w, h, rows, _ = board(mapcodec.read(os.path.join(MAPS, m + ".map26")))
    walls = [[x, y] for y in range(h) for x in range(w) if rows[y][x] in (1, 5)]
    json.dump({"walls": walls, "S": S, "D": D, "E": enemy, "who": 1, "window": 1, "retries": 3 + len(SL.get((m, seat), ())), "SL": SL.get((m, seat), ()), "fallback": fb, "hold": HOLD[(m, seat)] if hold else 0},
              open(os.path.join(dst, "tfx_cfg.json"), "w"))
    print(dst, S, D, "enemy core", enemy)
