"""Print decoded replay events in rounds 85-125 (mine attacks and spike strike) and per-round building counts."""
import json, sys
d = json.load(open(sys.argv[1]))
for e in d["events"]:
    if 85 <= e[0] <= 125:
        print("event", e)
for r in d["rounds"]:
    if r["r"] in (89, 93, 119, 121):
        print("round", r["r"], "A kinds", r["A"]["kinds"], "B kinds", r["B"]["kinds"])
