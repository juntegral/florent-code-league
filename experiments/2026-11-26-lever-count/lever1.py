#!/usr/bin/env python3
"""Lever count 1 (count-first stage, no verdict): which mid-game state separates who wins, from existing per-game
features (ops/features/*.json, both sides' curves at a 50-round step). Held-out and sealed games are skipped via
tools/replay/holdout.py with both team ids; verdict maps are skipped by name. Nothing is decoded here.

For a state X at round R, each game gives two sides; ratio = X_side / X_other. Bins follow the form of the lever in
docs/reference-alex-structure.md (<0.8, 0.8-1.25, >1.25). Output: share of sides in each bin that won.
"collected" is titanium collected = the tie-break quantity itself (R-TIE-01); it is listed only as a control: it is
partly the outcome, not a mechanism state."""
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
from holdout import Holdout  # noqa: E402

VERDICT_MAPS = {"lofoten", "samso", "inari"}
STATES = ("harvesters", "builders", "collected")
ROUNDS = (100, 150, 200)
TOP_N = 10


def at(curve, r):
    v = None
    for rr, x in curve:
        if rr <= r:
            v = x
    return v


def main():
    lad = sorted(glob.glob(os.path.join(ROOT, "loop", "ladder", "*-ladder.json")))[-1]
    teams = json.load(open(lad))["teams"]
    top = {t["team_id"] for t in teams if t["rank"] <= TOP_N}
    us = json.load(open(os.path.join(ROOT, "ops", "config.json")))["our_team_id"]
    ho = Holdout(ROOT)
    games = {"top_vs_top": [], "us_vs_top": []}
    skipped = {"holdout": 0, "verdict_map": 0, "short": 0, "draw": 0}
    for f in sorted(glob.glob(os.path.join(ROOT, "ops", "features", "*.json"))):
        d = json.load(open(f))
        ids = {s: d["teams"][s]["team_id"] for s in ("A", "B")}
        if d["map"] in VERDICT_MAPS:
            skipped["verdict_map"] += 1
            continue
        if any(ho.why(d["match_id"], d["map"], ids[s]) for s in ("A", "B")):
            skipped["holdout"] += 1
            continue
        if d.get("winner_side") not in ("A", "B"):
            skipped["draw"] += 1
            continue
        if ids["A"] in top and ids["B"] in top:
            games["top_vs_top"].append(d)
        elif us in ids.values() and (set(ids.values()) - {us}) <= top:
            games["us_vs_top"].append(d)
    print("ladder snapshot:", os.path.basename(lad), "top_n:", TOP_N)
    print("skipped:", skipped)
    for gname, gs in games.items():
        print("\n== %s: games %d" % (gname, len(gs)))
        print("  %-11s %4s  %-22s %-22s %-22s" % ("state", "R", "ratio<0.8 won/n", "0.8-1.25 won/n", ">1.25 won/n"))
        for st in STATES:
            for R in ROUNDS:
                bins = [[0, 0], [0, 0], [0, 0]]
                for d in gs:
                    if d["rounds"] < R:
                        continue
                    for s, o in (("A", "B"), ("B", "A")):
                        if gname == "us_vs_top" and d["teams"][s]["team_id"] != us:
                            continue
                        a = at(d["features"][s]["%s_curve" % st], R)
                        b = at(d["features"][o]["%s_curve" % st], R)
                        if a is None or b is None:
                            continue
                        ratio = (a + 0.5) / (b + 0.5)
                        k = 0 if ratio < 0.8 else (1 if ratio <= 1.25 else 2)
                        bins[k][1] += 1
                        bins[k][0] += d["winner_side"] == s
                cells = ["%d/%d (%s)" % (w, n, "-" if n == 0 else "%.0f%%" % (100.0 * w / n)) for w, n in bins]
                print("  %-11s %4d  %-22s %-22s %-22s" % (st, R, *cells))


if __name__ == "__main__":
    main()
