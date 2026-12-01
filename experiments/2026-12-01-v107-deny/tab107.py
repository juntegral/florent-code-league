import json
import sys
from collections import defaultdict
# usage: tab.py RES.jsonl [RES2 ...]  -> per (opp, map, seat, seed): arm -> W/L turns ti
rows = defaultdict(dict)
arms = []
for f in sys.argv[1:]:
    for line in open(f):
        d = json.loads(line)
        if d.get("fail"):
            print("FAIL", d)
            continue
        k = (d["map"], d["seat"], d["opp"], d["seed"])
        if d["us"] not in arms:
            arms.append(d["us"])
        dn = ",".join(x for x in d.get("deny", []) if ":go:" not in x)
        rows[k][d["us"]] = "%s%d %d/%d%s%s" % ("W" if d["us_w"] else "L", d["turns"], d["us_ti"], d["op_ti"],
                                              " ERR%d/%d" % (d["tb"], d["tle"]) if d["tb"] or d["tle"] else "",
                                              " [" + dn + "]" if dn else "")
print(" | ".join(["cell"] + arms))
for k in sorted(rows):
    print("%s %s %s s%d | " % k + " | ".join(rows[k].get(a, "-") for a in arms))
