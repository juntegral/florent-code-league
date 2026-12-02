#!/usr/bin/env python3
"""Scene atlas, step 3: print the scenes of scenes.py compactly, per cell, ranked.

Usage: python3 -I show.py SCENES_JSON [--cell map|seat] [--top K] [--mincons 0.3]
score = consistency x (1 + harm/60 + kills + core/60) for harmful kinds; expansion (harv) printed as an order line."""
import json
import sys

d = json.load(open(sys.argv[1]))
only = sys.argv[sys.argv.index("--cell") + 1] if "--cell" in sys.argv else None
top = int(sys.argv[sys.argv.index("--top") + 1]) if "--top" in sys.argv else 14
minc = float(sys.argv[sys.argv.index("--mincons") + 1]) if "--mincons" in sys.argv else 0.3


def score(c):
    a = c["per_game"]
    return c["cons"] * (1 + a.get("harm", 0) / 60 + a.get("kills", 0) + a.get("core", 0) / 60)


for key, c in d.items():
    if only and key != only:
        continue
    print("=== %s  them %s / us %s  N=%d  us W %d  v%s  conds %s  turns~%s" % (
        c["map"], c["them"], c["us"], c["N"], c["wins_us"], ",".join(map(str, c["versions"][-6:])),
        c["conds"], c["turns_med"]))
    print("    first harm r%s  first core dmg r%s  Ti col us/them %s/%s  r300 %s/%s  harv300 %s/%s  volt %s/%s" % (
        c["first_harm_med"], c["first_core_dmg_med"], c["ti_us_med"], c["ti_th_med"], c["ti300_us_med"],
        c["ti300_th_med"], c["h300_us_med"], c["h300_th_med"], c["volt_us_med"], c["volt_th_med"]))
    hv = sorted([x for x in c["clusters"] if x["kind"] == "harv" and x["cons"] >= 0.5], key=lambda x: x["r_med"])
    print("    harv order: " + " ".join("%s%s@%d(%d/%d)" % ("V" if "4" in x["how"] else "", tuple(x["tile"]), x["r_med"],
                                                        x["games"], x["N"]) for x in hv[:12]))
    cl = [x for x in c["clusters"] if x["kind"] != "harv" and x["cons"] >= minc]
    cl.sort(key=lambda x: -score(x))
    for x in cl[:top]:
        e = x["ex"][0]
        print("  %-12s %-9s r%d [%d-%d] %d/%d W%d (cell W%d) du=%s %s %s | ex %s g%d r%d v%s %s" % (
            x["kind"], tuple(x["tile"]), x["r_med"], x["r_min"], x["r_max"], x["games"], x["N"], x["w_with"],
            x["w_cell"], x["du"], json.dumps(x["per_game"]), json.dumps(x["how"])[:60], e[0][:8], e[1], e[2], e[3],
            json.dumps(e[5])[:150]))
