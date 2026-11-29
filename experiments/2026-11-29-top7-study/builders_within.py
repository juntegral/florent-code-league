"""Builder count at r50 vs win, inside each top-7 team's games against other top-7 teams (ops/features).
Usage: python3 -I experiments/2026-11-29-top7-study/builders_within.py"""
import collections
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import TOP7, feature_games  # noqa: E402


def at(curve, r):
    v = None
    for rr, x in curve:
        if rr <= r:
            v = x
    return v


c = collections.defaultdict(lambda: [0, 0])
for f in feature_games():
    ids = [f["teams"][s]["team_id"] for s in "AB"]
    if not all(i in TOP7 for i in ids):
        continue
    for s in "AB":
        b50 = at(f["features"][s]["builders_curve"], 50)
        k = (TOP7[ids["AB".index(s)]], b50)
        c[k][0] += f["winner_side"] == s
        c[k][1] += 1
for k in sorted(c):
    print("%-14s builders@r50=%s  won %d / %d" % (k[0], k[1], c[k][0], c[k][1]))
