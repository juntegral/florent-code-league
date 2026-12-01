"""python3 -I fixity.py > fixity.out (after profile.py): how fixed is each team's order? Per (map, team): the first three
harvester tiles by median round (built in >= 30% of games): repeat rate and first-round inter-quartile range."""
import json, os, statistics as st
HERE = os.path.dirname(os.path.abspath(__file__))
P = json.load(open(os.path.join(HERE, "profiles.json")))["prof"]
reps, iqrs = [], []
for k, p in sorted(P.items()):
    hs = sorted([o for o in p["tiles"] if o["kinds"].get("harvester") and o["kinds"]["harvester"] / p["n"] >= .3],
                key=lambda o: o["r_harv"][1])[:3]
    r = [o["kinds"]["harvester"] / p["n"] for o in hs]
    i = [o["r_harv"][2] - o["r_harv"][0] for o in hs]
    reps += r; iqrs += i
    print("%-20s n %3d  first3 rep %s  IQR %s" % (k, p["n"], " ".join("%.2f" % x for x in r), " ".join("%g" % x for x in i)))
print("all cells: first-3 harvester repeat median %.2f (share >= 0.9: %.2f), first-round IQR median %.1f (share <= 5: %.2f)" % (
    st.median(reps), sum(x >= .9 for x in reps) / len(reps), st.median(iqrs), sum(x <= 5 for x in iqrs) / len(iqrs)))
