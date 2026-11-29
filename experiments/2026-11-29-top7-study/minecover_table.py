"""Table of minecover.jsonl per team (non-oresund games): share of delivering tiles with an own mine (m1) / any own guard (g1)
within Chebyshev 1 at r100/r200/r400, mines alive far from the core, enemy builders killed by its mines, belts and harvesters
it lost to enemy damage per game.
Usage: python3 -I experiments/2026-11-29-top7-study/minecover_table.py"""
import collections
import json
import os
import statistics

HERE = os.path.dirname(os.path.abspath(__file__))
by = collections.defaultdict(list)
for l in open(os.path.join(HERE, "minecover.jsonl")):
    r = json.loads(l)
    by[r["team"]].append(r)


def med(L):
    L = [x for x in L if x is not None]
    return statistics.median(L) if L else None


print("%-14s %4s %7s %7s %7s %7s %7s %8s %8s %8s %8s" % ("team", "n", "m1@100", "m1@200", "m1@400", "g1@200", "minesFar", "mineKill",
                                                       "beltLost", "harvLost", "win%"))
for t, L in sorted(by.items()):
    c = lambda r, k, f: (r["cover"].get(k) or {}).get(f)  # noqa: E731
    print("%-14s %4d %7s %7s %7s %7s %7s %8s %8s %8s %8.0f" % (
        t, len(L), med([c(r, "100", "m1") for r in L]), med([c(r, "200", "m1") for r in L]), med([c(r, "400", "m1") for r in L]),
        med([c(r, "200", "g1") for r in L]), med([c(r, "200", "mines_far") for r in L]),
        "%.2f" % (sum(r["mine_kills_bots"] for r in L) / len(L)), med([r["belts_lost_enemy"] for r in L]),
        med([r["harv_lost_enemy"] for r in L]), 100.0 * sum(r["won"] for r in L) / len(L)))
