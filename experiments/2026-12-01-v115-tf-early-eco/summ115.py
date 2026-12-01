"""v115 summary of run115.py results: per (map, seat, opp, us) wins, mean h5 / h10 / Ti r100 / r200 / end, TLE, Tracebacks,
fails; then per (map, seat, opp) the paired flips of each variant against the base label (same seed).
  python3 -I summ115.py BASE_LABEL RES.jsonl [RES.jsonl ...]"""
import json
import sys
from collections import defaultdict

base = sys.argv[1]
rows = {}
for p in sys.argv[2:]:
    for l in open(p):
        r = json.loads(l)
        rows[(r["us"], r["opp"], r["map"], r["seat"], r["seed"])] = r
g = defaultdict(list)
for k, r in rows.items():
    g[(r["map"], r["seat"], r["opp"], r["us"])].append(r)


def mean(v):
    v = [x for x in v if x is not None]
    return "%.0f" % (sum(v) / len(v)) if v else "-"


print("| map | seat | opp | us | W/n | seeds | h5 | h10 | Ti r100 | Ti r200 | Ti end | opp Ti end | TLE | tb | fail |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for (m, s, o, u), rs in sorted(g.items()):
    rs.sort(key=lambda r: r["seed"])
    ok = [r for r in rs if "fail" not in r]
    print("| %s | %s | %s | %s | %d/%d | %s | %s | %s | %s | %s | %s | %s | %d | %d | %d |" % (
        m, s, o, u, sum(1 for r in ok if r["w"] == "W"), len(ok), ",".join(str(r["seed"]) for r in ok),
        mean([r["h5"] for r in ok]), mean([r["h10"] for r in ok]), mean([r["ti100"] for r in ok]),
        mean([r["ti200"] for r in ok]), mean([r["ti"] for r in ok]), mean([r["op_ti"] for r in ok]),
        sum(r["tle"] for r in ok), sum(r["tb"] for r in ok), len(rs) - len(ok)))
print()
for (m, s, o, u), rs in sorted(g.items()):
    if u == base:
        continue
    bs = {r["seed"]: r for r in g.get((m, s, o, base), []) if "fail" not in r}
    lw = wl = same = 0
    for r in rs:
        b = bs.get(r["seed"])
        if b is None or "fail" in r:
            continue
        if b["w"] != "W" and r["w"] == "W":
            lw += 1
        elif b["w"] == "W" and r["w"] != "W":
            wl += 1
        else:
            same += 1
    print("flips %s %s v %s: %s vs %s  L->W %d  W->L %d  same %d" % (m, s, o, u, base, lw, wl, same))
