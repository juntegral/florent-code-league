"""Winner minus loser inside top-7 vs top-7 games (ops/features, older versions): which early metric goes with the win?
Usage: python3 -I experiments/2026-11-29-top7-study/paired_features.py
For each metric: games where winner > loser / winner < loser / tie, and the median of (winner - loser).
Split by how the game ended (core_destroyed vs. r1000 tiebreak)."""
import collections
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import TOP7, feature_games  # noqa: E402


def at(curve, r):
    v = None
    for rr, x in curve:
        if rr <= r:
            v = x
    return v


def metrics(ft):
    b = ft["built"]
    return {"builders_r50": at(ft["builders_curve"], 50), "builders_r100": at(ft["builders_curve"], 100),
            "harv_r100": ft["harvesters_at_100"], "harv_r250": ft["harvesters_at_250"],
            "ti_r50": at(ft["collected_curve"], 50), "ti_r100": at(ft["collected_curve"], 100),
            "ti_r150": at(ft["collected_curve"], 150), "ti_r200": at(ft["collected_curve"], 200),
            "first_harv_r": ft["first_harvester_round"], "spikes": b.get("spike", 0), "mines": b.get("mine", 0),
            "barriers": b.get("barrier", 0), "sentinels": b.get("sentinel", 0), "gunners": b.get("gunner", 0),
            "launchers": b.get("launcher", 0), "voltium": ft["voltium_collected"] or 0, "harv_built": b.get("harvester", 0),
            "conveyors": b.get("conveyor", 0)}


res = collections.defaultdict(lambda: collections.defaultdict(list))
ng = collections.Counter()
for f in feature_games():
    ids = [f["teams"][s]["team_id"] for s in "AB"]
    if not all(i in TOP7 for i in ids) or f["winner_side"] not in ("A", "B"):
        continue
    w = f["winner_side"]
    lo = "B" if w == "A" else "A"
    kind = "kill" if f["win_condition"] == "core_destroyed" else "r1000"
    if f["rounds"] < 200 and kind != "kill":
        continue
    ng[kind] += 1
    mw, ml = metrics(f["features"][w]), metrics(f["features"][lo])
    for k in mw:
        if mw[k] is None or ml[k] is None:
            continue
        for kk in (kind, "all"):
            res[kk][k].append(mw[k] - ml[k])
for kind in ("all", "kill", "r1000"):
    print("== %s (games %s)" % (kind, ng[kind] if kind != "all" else sum(ng.values())))
    for k, L in res[kind].items():
        print("  %-14s win>lose %3d  win<lose %3d  tie %3d  median diff %g" % (
            k, sum(1 for x in L if x > 0), sum(1 for x in L if x < 0), sum(1 for x in L if x == 0), statistics.median(L)))
