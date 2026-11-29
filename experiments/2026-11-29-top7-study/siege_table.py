"""Table of siege.jsonl per attacking team: how often, how many, how early, how close, what it kills, enemy income before/after.
Usage: python3 -I experiments/2026-11-29-top7-study/siege_table.py [siege.jsonl]"""
import collections
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
rows = [json.loads(l) for l in open(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "siege.jsonl"))]


def med(L):
    L = [x for x in L if x is not None]
    return statistics.median(L) if L else None


by = collections.defaultdict(list)
for r in rows:
    by[r["team"]].append(r)
print("%-14s %4s %6s %5s %6s %5s %5s %6s %7s %7s %8s %8s %s" % ("team", "n", "siege%", "nMed", "first", "dMin", "dMed", "life",
                                                              "incB", "incA", "oppTiE", "win%sg", "victims(sum) / spike deaths(sum)"))
for team, L in sorted(by.items()):
    S = [r for r in L if r["n"] >= 3]
    vic = collections.Counter()
    death = collections.Counter()
    for r in S:
        vic.update(r.get("victims", {}))
        death.update(r.get("spike_death", {}))
    print("%-14s %4d %6.0f %5s %6s %5s %5s %6s %7s %7s %8s %8s %s / %s" % (
        team, len(L), 100.0 * len(S) / len(L), med([r["n"] for r in S]), med([r.get("first_r") for r in S]),
        med([r.get("dist_min") for r in S]), med([r.get("dist_med") for r in S]), med([r.get("life_med") for r in S]),
        med([r.get("opp_income_before") for r in S]), med([r.get("opp_income_after") for r in S]),
        med([r.get("opp_ti_end") for r in S]),
        "%.0f" % (100.0 * sum(r["won"] for r in S) / len(S)) if S else "-", dict(vic.most_common(5)), dict(death)))
print()
print("siege (>=3 spikes r2<=64 of the enemy core) vs no siege, win% of the attacker, by team:")
for team, L in sorted(by.items()):
    S = [r for r in L if r["n"] >= 3]
    NS = [r for r in L if r["n"] < 3]
    f = lambda X: "%d/%d" % (sum(r["won"] for r in X), len(X))  # noqa: E731
    print("  %-14s siege %s   no-siege %s" % (team, f(S), f(NS)))
