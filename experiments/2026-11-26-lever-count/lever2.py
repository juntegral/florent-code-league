#!/usr/bin/env python3
"""Lever count 2 (no verdict): conversion. Cross-tab of the harvester ratio and the titanium-collected ratio at R,
for our sides against top-10 teams and for top-vs-top sides. Same game filter as lever1.py. A side with more
harvesters but not more titanium collected has harvesters that do not deliver (mechanism question for the decode count)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lever1  # noqa: E402
import glob, json  # noqa: E401,E402


def binr(a, b):
    r = (a + 0.5) / (b + 0.5)
    return 0 if r < 0.8 else (1 if r <= 1.25 else 2)


def main():
    ROOT = lever1.ROOT
    lad = sorted(glob.glob(os.path.join(ROOT, "loop", "ladder", "*-ladder.json")))[-1]
    top = {t["team_id"] for t in json.load(open(lad))["teams"] if t["rank"] <= lever1.TOP_N}
    us = json.load(open(os.path.join(ROOT, "ops", "config.json")))["our_team_id"]
    ho = lever1.Holdout(ROOT)
    names = ("<0.8", "0.8-1.25", ">1.25")
    for R in (100, 150):
        tabs = {"us_vs_top": {}, "top_vs_top": {}}
        for f in sorted(glob.glob(os.path.join(ROOT, "ops", "features", "*.json"))):
            d = json.load(open(f))
            ids = {s: d["teams"][s]["team_id"] for s in ("A", "B")}
            if d["map"] in lever1.VERDICT_MAPS or any(ho.why(d["match_id"], d["map"], ids[s]) for s in "AB"):
                continue
            if d.get("winner_side") not in ("A", "B") or d["rounds"] < R:
                continue
            for s, o in (("A", "B"), ("B", "A")):
                if ids["A"] in top and ids["B"] in top:
                    g = "top_vs_top"
                elif ids[s] == us and ids[o] in top:
                    g = "us_vs_top"
                else:
                    continue
                F, G = d["features"][s], d["features"][o]
                h = binr(lever1.at(F["harvesters_curve"], R), lever1.at(G["harvesters_curve"], R))
                c = binr(lever1.at(F["collected_curve"], R), lever1.at(G["collected_curve"], R))
                cell = tabs[g].setdefault((h, c), [0, 0])
                cell[1] += 1
                cell[0] += d["winner_side"] == s
        for g, t in tabs.items():
            print("\n== R=%d %s  rows: harvester ratio, cols: collected ratio, cell won/n" % (R, g))
            print("  %-10s" % "" + "".join("%-16s" % n for n in names))
            for h in range(3):
                print("  %-10s" % names[h] + "".join("%-16s" % ("%d/%d" % tuple(t.get((h, c), [0, 0]))) for c in range(3)))


if __name__ == "__main__":
    main()
