#!/usr/bin/env python3
"""Builds the THX test opponents (thx_main.py) for the width-2 pit maps: one upload-shaped folder per (map, proxy seat,
variant) under OUT, from a base bot folder (experiments/2026-11-29-v37/mkup.py). Scratch only, never uploaded.
  python3 -I mkthx.py OUT BASEFOLDER

Variants (decoded server games, README.md here; tiles in engine coordinates, the proxy's own seat):
  clk  Clankers: launcher L beside the pit, every throw onto the same tile T (andoya 110 of 259 landings on seat A hit
       (10,2); sognefjord 53 of 149 hit (16,8)), first raider r15, then every 25 rounds, 14 raiders.
  rot  TF / Pantheon / Fable / Merch: the launcher in front of the enemy core, the first raider born r0 (thrown r6-8,
       as TF r6-7, Pantheon r4, Fable r5, Merch r7), then every 30 rounds, 12 raiders; the throws go round the landing
       tiles most often hit on that seat (andoya A: (9,5) 22, (10,9) 18, (10,5) 12, ...)."""
import json
import os
import shutil
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "tools", "mapgen"))
import mapcodec  # noqa: E402
from mapid_build import board  # noqa: E402

MAPS = "/home/user/florent-code-league/maps"
HERE = os.path.dirname(os.path.abspath(__file__))
# proxy seat B (the victim is seat A); seat A is the mirror x -> W - 1 - x
WIDTH = {"andoya": 24, "sognefjord": 36}
CORE_A = {"andoya": (2, 5), "sognefjord": (2, 11)}
VAR = {
    ("andoya", "clk"): dict(L=(13, 2), Q=(14, 2), T=[(10, 2)], mode="fixed", first=15, period=25, cap=14),
    ("andoya", "rot"): dict(L=(13, 5), Q=(14, 5), T=[(9, 5), (10, 9), (10, 5), (9, 3), (9, 7), (10, 6), (9, 4), (10, 4),
                                                   (9, 8), (9, 6), (10, 8), (8, 4)], mode="rot", first=0, period=30, cap=12),
    ("sognefjord", "clk"): dict(L=(19, 8), Q=(20, 8), T=[(16, 8)], mode="fixed", first=15, period=25, cap=14),
    ("sognefjord", "rot"): dict(L=(19, 11), Q=(19, 12), T=[(14, 11), (16, 10), (15, 12), (14, 12), (14, 10), (15, 11),
                                                         (15, 9), (16, 8), (15, 13)], mode="rot", first=0, period=30, cap=12),
}


def mir(m, t):
    return (WIDTH[m] - 1 - t[0], t[1])


out, base = sys.argv[1], sys.argv[2]
for (m, v), c in sorted(VAR.items()):
    w, h, rows, _ = board(mapcodec.read(os.path.join(MAPS, m + ".map26")))
    walls = [[x, y] for y in range(h) for x in range(w) if rows[y][x] in (1, 5)]
    for seat in "AB":
        cfg = dict(c)
        if seat == "B":
            cfg["E"] = CORE_A[m]
        else:
            cfg.update(L=mir(m, c["L"]), Q=mir(m, c["Q"]), T=[mir(m, t) for t in c["T"]],
                       E=(WIDTH[m] - 2 - CORE_A[m][0], CORE_A[m][1]))
        cfg["walls"] = walls
        dst = os.path.join(out, "thx%s_%s%s" % (v, m, seat))
        if os.path.isdir(dst):
            shutil.rmtree(dst)
        shutil.copytree(base, dst)
        os.rename(os.path.join(dst, "main.py"), os.path.join(dst, "real_main.py"))
        shutil.copy(os.path.join(HERE, "thx_main.py"), os.path.join(dst, "main.py"))
        json.dump(cfg, open(os.path.join(dst, "thx_cfg.json"), "w"))
        print(dst, "L", cfg["L"], "Q", cfg["Q"], "T", cfg["T"][:3], "E", cfg["E"], "w,h", w, h)
