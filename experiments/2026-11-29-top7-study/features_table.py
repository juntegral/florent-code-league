"""Table from ops/features (intel.py decodes, older team versions): medians per top-7 team vs. us.
Usage: python3 -I experiments/2026-11-29-top7-study/features_table.py [--min-our-version 30]
Columns: n games, win%, builders r50/r100, harvesters r100/r250, Ti collected r100/r200/r400/end (50-round curve),
spikes, sentinels, gunners, launchers, mines, barriers built, Voltium collected, share of games ended by core kill (won)."""
import argparse
import collections
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import TOP7, US, feature_games  # noqa: E402


def at(curve, r):
    v = None
    for rr, x in curve:
        if rr <= r:
            v = x
    return v


ap = argparse.ArgumentParser()
ap.add_argument("--min-our-version", type=int, default=30)
a = ap.parse_args()
rows = collections.defaultdict(list)
for f in feature_games():
    for s in "AB":
        t = f["teams"][s]
        o = f["teams"]["B" if s == "A" else "A"]
        if t["team_id"] in TOP7:
            key = TOP7[t["team_id"]] + (" vsTop" if o["team_id"] in TOP7 else (" vsUs" if o["team_id"] == US else " vsOther"))
        elif t["team_id"] == US and (t["version"] or 0) >= a.min_our_version:
            key = "us(v>=%d)" % a.min_our_version + (" vsTop" if o["team_id"] in TOP7 else " vsOther")
        else:
            continue
        ft = f["features"][s]
        b = ft["built"]
        rows[key].append({
            "won": f["winner_side"] == s, "kill": f["winner_side"] == s and f["win_condition"] == "core_destroyed",
            "lostkill": f["winner_side"] != s and f["win_condition"] == "core_destroyed",
            "b50": at(ft["builders_curve"], 50), "b100": at(ft["builders_curve"], 100),
            "h100": ft["harvesters_at_100"], "h250": ft["harvesters_at_250"],
            "c100": at(ft["collected_curve"], 100), "c200": at(ft["collected_curve"], 200), "c400": at(ft["collected_curve"], 400),
            "cend": ft["collected_final"], "rounds": ft["rounds"],
            "spk": b.get("spike", 0), "sen": b.get("sentinel", 0), "gun": b.get("gunner", 0), "lau": b.get("launcher", 0),
            "mine": b.get("mine", 0), "bar": b.get("barrier", 0), "volt": ft["voltium_collected"] or 0,
            "fh": ft["first_harvester_round"]})
cols = ["b50", "b100", "h100", "h250", "c100", "c200", "c400", "cend", "spk", "sen", "gun", "lau", "mine", "bar", "volt", "fh"]
print("%-24s %4s %5s %5s %5s " % ("team", "n", "win%", "kill%", "lostK%") + " ".join("%6s" % c for c in cols))
for k in sorted(rows):
    L = rows[k]
    med = lambda c: statistics.median([x[c] for x in L if x[c] is not None]) if any(x[c] is not None for x in L) else None  # noqa: E731
    print("%-24s %4d %5.0f %5.0f %5.0f " % (k, len(L), 100 * sum(x["won"] for x in L) / len(L), 100 * sum(x["kill"] for x in L) / len(L),
                                          100 * sum(x["lostkill"] for x in L) / len(L)) +
          " ".join("%6s" % ("-" if med(c) is None else ("%g" % med(c))) for c in cols))
