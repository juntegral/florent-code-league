"""Ore conquest: where each team's Ti harvesters stand (own half s < -0.25, middle, enemy half s > 0.25; s as in extract.py),
harvester-rounds per zone, retaken ores (an enemy harvester stood on the tile earlier), first non-own harvester round.
Usage: python3 -I experiments/2026-11-29-top7-study/zones.py   (non-oresund games)"""
import collections
import json
import os
import statistics

HERE = os.path.dirname(os.path.abspath(__file__))
by = collections.defaultdict(list)
for l in open(os.path.join(HERE, "sides.jsonl")):
    r = json.loads(l)
    if r["map"] != "oresund":
        by[r["team"]].append(r)
print("%-14s %4s %8s %8s %8s %10s %10s %9s %9s %12s" % ("team", "n", "own/g", "mid/g", "enemy/g", "midRnd%", "enemyRnd%", "retake/g",
                                                       "games_e%", "1st nonown r"))
for t, L in sorted(by.items()):
    z = collections.Counter()
    zr = collections.Counter()
    for r in L:
        z.update(r["harv_zone"])
        zr.update(r["harv_zone_rounds"])
    tot = sum(zr.values()) or 1
    fn = [r["first_nonown_harv_r"] for r in L if r["first_nonown_harv_r"] is not None]
    print("%-14s %4d %8.1f %8.1f %8.1f %9.0f%% %9.0f%% %9.2f %8.0f%% %12s" % (
        t, len(L), z["own"] / len(L), z["mid"] / len(L), z["enemy"] / len(L), 100.0 * zr["mid"] / tot, 100.0 * zr["enemy"] / tot,
        sum(r["harv_retaken"] for r in L) / len(L), 100.0 * sum(1 for r in L if r["harv_zone"]["enemy"] > 0) / len(L),
        statistics.median(fn) if fn else "-"))
