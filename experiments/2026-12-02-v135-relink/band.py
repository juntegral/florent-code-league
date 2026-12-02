"""Cut events by distance band (measure.py rows). python3 -I band.py ROWS.jsonl [--res 0|1]
Per band of the nearest cut tile's Chebyshev distance to the core block: events per game, harvesters cut, share relinked
while alive / died first / still cut at the end, median relink rounds, share with an enemy spike beside a cut tile at the
cut, median rounds that spike stayed, share of the cut harvesters' disconnected rounds with a spike beside the cut."""
import json, statistics as st, sys
from collections import defaultdict

rows = [json.loads(l) for l in open(sys.argv[1])]
rows = [r for r in rows if "error" not in r]
if "--res" in sys.argv:
    v = float(sys.argv[sys.argv.index("--res") + 1])
    rows = [r for r in rows if r["us"] == v]
g = len(rows)
B = defaultdict(lambda: defaultdict(list))
for r in rows:
    for e in r["events"]:
        if e["cause"] != "destroyed":
            continue
        d = e["dist"]
        b = "<=2" if d <= 2 else "3-4" if d <= 4 else "5-8" if d <= 8 else "9+"
        x = B[b]
        x["ev"].append(1)
        x["spike"].append(1 if e["spike"] else 0)
        if e["spike"]:
            x["stay"].append(e["spike_stay"] if e["spike_stay"] is not None else r["turns"] - e["r"])
        for h in e["hids"]:
            rel = e["rel"].get(str(h))
            x["h"].append(1)
            x["rel"].append(1 if rel and "after" in rel else 0)
            x["died"].append(1 if rel and "died" in rel else 0)
            if rel and "after" in rel:
                x["after"].append(rel["after"])
            x["cov"].append(e["cov"].get(str(h), 0))
            x["dis"].append(e["dis"].get(str(h), 0))
print("games %d" % g)
print("| band | events/g | harv | relinked | died first | still cut | rel med | spike at cut | spike stay med | covered |")
print("|---|---|---|---|---|---|---|---|---|---|")
for b in ("<=2", "3-4", "5-8", "9+"):
    x = B[b]
    n = max(1, len(x["h"]))
    print("| %s | %.2f | %d | %.2f | %.2f | %.2f | %s | %.2f | %s | %.2f |" % (
        b, len(x["ev"]) / max(1, g), len(x["h"]), sum(x["rel"]) / n, sum(x["died"]) / n,
        1 - (sum(x["rel"]) + sum(x["died"])) / n, st.median(x["after"]) if x["after"] else "-",
        sum(x["spike"]) / max(1, len(x["ev"])), st.median(x["stay"]) if x["stay"] else "-",
        sum(x["cov"]) / max(1, sum(x["dis"]))))
