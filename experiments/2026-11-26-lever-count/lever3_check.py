#!/usr/bin/env python3
"""Main-session re-count of lever3's key tables from lever3_rows.jsonl (independent of lever3_tables.py)."""
import json
from collections import defaultdict
rows = [json.loads(l) for l in open(__file__.replace("lever3_check.py", "lever3_rows.jsonl"))]
games = defaultdict(dict)
for r in rows:
    games[(r["group"], r["match_id"], r["game"])][r["side"]] = r
def b(x):
    return 0 if x < 0.8 else (1 if x <= 1.25 else 2)
for R in ("100", "150"):
    for g in ("a", "b"):
        bins = [[0, 0] for _ in range(3)]
        reasons = defaultdict(int); tot = 0
        for (gg, _, _), sides in games.items():
            if gg != g or len(sides) != 2:
                continue
            for s, o in (("A", "B"), ("B", "A")):
                me, ot = sides[s], sides[o]
                if g == "a" and not me["is_us"]:
                    continue
                if R not in me["R"] or R not in ot["R"]:
                    continue
                m, t = me["R"][R], ot["R"][R]
                k = b((m["connected_ti"] + .5) / (t["connected_ti"] + .5))
                bins[k][1] += 1; bins[k][0] += me["won"]
                if (m["harvesters"] + .5) / (t["harvesters"] + .5) >= 1.25:
                    tot += m["harvesters"]
                    reasons["delivering_ti"] += m["connected_ti"]
                    for kk, v in m["reasons"].items():
                        reasons[kk] += v
        print("R=%s group %s connected_ti bins won/n:" % (R, g), ["%d/%d" % tuple(x) for x in bins])
        print("   harvester-ahead sides, share of harvesters:", {k: "%.0f%%" % (100.0 * v / tot) for k, v in sorted(reasons.items())})

# all sides (not only harvester-ahead): where harvesters went
for R in ("100", "150"):
    for g in ("a", "b"):
        reasons = defaultdict(int); tot = 0; nsides = 0; iso_sides = 0
        for (gg, _, _), sides in games.items():
            if gg != g or len(sides) != 2:
                continue
            for s in ("A", "B"):
                me = sides[s]
                if (g == "a" and not me["is_us"]) or R not in me["R"]:
                    continue
                m = me["R"][R]; nsides += 1; tot += m["harvesters"]; reasons["delivering_ti"] += m["connected_ti"]
                iso_sides += m["reasons"]["isolated"] > 0
                for kk, v in m["reasons"].items():
                    reasons[kk] += v
        print("ALL R=%s group %s sides %d, harvesters %d:" % (R, g, nsides, tot),
              {k: "%.0f%%" % (100.0 * v / tot) for k, v in sorted(reasons.items())}, "sides with >=1 isolated: %d" % iso_sides)
