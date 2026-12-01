"""Summarise run111.py results (us-W/L).  python3 -I summ111.py RES.jsonl ...
Per (seat, opp, arm): W/n, mean r60 / r100 connected harvesters (ours), mean Ti collected r100 / r200 / end, TB / TLE;
then the paired flips of each arm against v75 (same opp, seat, seed): L->W and W->L with the seeds."""
import json
import sys
from collections import defaultdict

rows = []
for f in sys.argv[1:]:
    for line in open(f):
        d = json.loads(line)
        if not d.get("fail"):
            rows.append(d)
key = {}
for d in rows:
    key[(d["us"], d["opp"], d["map"], d["seat"], int(d["seed"]))] = d
g = defaultdict(list)
for d in key.values():
    g[(d["map"], d["seat"], d["opp"], d["us"])].append(d)


def mean(v):
    v = [x for x in v if x is not None]
    return round(sum(v) / len(v), 1) if v else "-"


print("| map | seat | opp | arm | us W/n | r60 conn | r100 conn | Ti r100 | Ti r200 | Ti end | TB/TLE |")
print("|---|---|---|---|---|---|---|---|---|---|---|")
for k in sorted(g):
    v = g[k]
    w = sum(1 for d in v if d.get("us_w"))
    ti = [d.get("ti") or [None] * 3 for d in v]
    print("| %s | %s | %s | %s | %d/%d | %s | %s | %s | %s | %s | %d/%d |" % (
        k[0], k[1], k[2], k[3], w, len(v), mean([d.get("c60") for d in v]), mean([d.get("c100") for d in v]),
        mean([t[0] for t in ti]), mean([t[1] for t in ti]), mean([t[2] for t in ti]),
        sum(d.get("tb", 0) for d in v), sum(d.get("tle", 0) for d in v)))
print()
fl = defaultdict(lambda: [[], []])
for (us, opp, m, seat, seed), d in key.items():
    if us == "v75":
        continue
    b = key.get(("v75", opp, m, seat, seed))
    if not b:
        continue
    if d.get("us_w") and not b.get("us_w"):
        fl[(us, seat, opp)][0].append(seed)
    elif b.get("us_w") and not d.get("us_w"):
        fl[(us, seat, opp)][1].append(seed)
print("| arm | seat | opp | L->W seeds | W->L seeds |")
print("|---|---|---|---|---|")
for k in sorted(fl):
    print("| %s | %s | %s | %s | %s |" % (k[0], k[1], k[2], sorted(fl[k][0]) or "-", sorted(fl[k][1]) or "-"))
