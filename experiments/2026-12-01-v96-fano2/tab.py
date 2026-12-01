"""us-W/L table from rungames jsonl files (several) for fano jobs: rows (opp, our seat), cols arms, cells per seed.
Our side = the arm (non rusht/cutt/v75 side; for vNN mirror rows, the arm side).
  python3 -I tab.py FILE ..."""
import json, sys, collections

OPP = ("rusht", "cutt", "v75", "v75old")
cell = collections.defaultdict(dict)
bad = 0
for fn in sys.argv[1:]:
    for l in open(fn):
        l = l.strip()
        if not l.startswith("{"):
            continue
        d = json.loads(l)
        if d.get("map") is None:
            continue
        a, b = d["A"], d["B"]
        if a in OPP and b not in OPP:
            arm, seat, opp = b, "B", a
        elif b in OPP and a not in OPP:
            arm, seat, opp = a, "A", b
        else:
            arm, seat, opp = b, "B", a     # base vs base: count B
        us = d["winner"] == seat
        bad += (d.get("tracebacks") or 0) + sum((d.get("tled") or {}).values()) + len(d.get("errors") or {})
        cell[(d["map"], opp, seat, arm)][int(d["seed"])] = ("W" if us else "L") + str(d["turns"])
rows = sorted({k[:3] for k in cell})
arms = sorted({k[3] for k in cell})
for r in rows:
    for a in arms:
        c = cell.get(r + (a,))
        if c:
            w = sum(v[0] == "W" for v in c.values())
            print("%-8s %-6s %s %-6s %d/%d  %s" % (r[0], r[1], r[2], a, w, len(c), " ".join("s%d:%s" % (s, c[s]) for s in sorted(c))))
print("errors+tracebacks+tled", bad)
