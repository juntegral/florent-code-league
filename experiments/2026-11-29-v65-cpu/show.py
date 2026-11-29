"""Summary of run.py JSON lines: per game, per side max unit-turn us, turns >= 5 / 6 ms, tled, 3 slowest turns.
  python3 -I show.py RES..."""
import json, sys
for f in sys.argv[1:]:
    for l in open(f):
        d = json.loads(l)
        print(d["map"], d["seed"], d["A"], d["B"], "r", d.get("rounds"), "tb", d["tb"], d.get("dec", ""))
        for t in "AB":
            if "s" + t in d:
                s = d["s" + t]
                print("   %s max %6d n5 %3d n6 %3d tled %s top %s" % (t, s["max"], s["n5"], s["n6"], s["tled"], s["top"][:3]))
