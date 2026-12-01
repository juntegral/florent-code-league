"""v87 summary of rungames.py JSON lines: per (arm, map, opponent, arm's seat) wins / games and mean Ti arm / opp, the
paired flips of each arm against v75 (same map, seed, opponent, seat; the mirror opponent is v75 itself), errors.
  python3 -I games87.py RES.jsonl ... [--arms S3 ...]"""
import collections
import json
import sys

args = sys.argv[1:]
arms = None
if "--arms" in args:
    i = args.index("--arms")
    arms, args = args[i + 1:], args[:i]
G = []
for f in args:
    G += [json.loads(l) for l in open(f) if l.strip()]
res = {}
bad = 0
for g in G:
    bad += g.get("tracebacks", 0) + sum((g.get("tled") or {}).values()) + (1 if g.get("exit") else 0) + len(g.get("errors") or {})
    for seat, oseat in (("A", "B"), ("B", "A")):
        a, o = g[seat], g[oseat]
        if a in ("rusht", "cutt") or (a == "v75" and o == "v75"):
            continue
        if a == "v75" and o not in ("rusht", "cutt"):
            continue   # the mirror row is read from the arm's side
        res[(a, g["map"], o, seat, int(g["seed"]))] = (g["winner"] == seat, g["ti" + seat], g["ti" + oseat], g["turns"])
# the v75 mirror baseline: v75 vs v75 on the same seed, seat as given
for g in G:
    if g["A"] == "v75" and g["B"] == "v75":
        for seat, oseat in (("A", "B"), ("B", "A")):
            res[("v75", g["map"], "v75", seat, int(g["seed"]))] = (g["winner"] == seat, g["ti" + seat], g["ti" + oseat], g["turns"])
cells = collections.defaultdict(list)
for (a, m, o, s, sd), v in res.items():
    cells[(a, m, o, s)].append(v)
names = sorted({k[0] for k in cells}, key=lambda a: (a != "v75", a))
if arms:
    names = [n for n in names if n in arms or n == "v75"]
print("| map / opp / seat | " + " | ".join(names) + " |")
print("|---|" + "---|" * len(names))
for m, o, s in sorted({k[1:] for k in cells}):
    row = []
    for a in names:
        v = cells.get((a, m, o, s), [])
        row.append("%d/%d, %d / %d" % (sum(x[0] for x in v), len(v), sum(x[1] or 0 for x in v) / max(1, len(v)),
                                       sum(x[2] or 0 for x in v) / max(1, len(v))) if v else "-")
    print("| %s %s %s | %s |" % (m, o, s, " | ".join(row)))
for a in names[1:]:
    lw = [k for k in res if k[0] == a and ("v75",) + k[1:] in res and not res[("v75",) + k[1:]][0] and res[k][0]]
    wl = [k for k in res if k[0] == a and ("v75",) + k[1:] in res and res[("v75",) + k[1:]][0] and not res[k][0]]
    same = [k for k in res if k[0] == a and k[1] != "sognefjord" and ("v75",) + k[1:] in res
            and res[k] == res[("v75",) + k[1:]]]
    oth = [k for k in res if k[0] == a and k[1] != "sognefjord"]
    print("%s vs v75: L->W %d %s, W->L %d %s; other maps identical (winner, Ti, round) %d/%d" % (
        a, len(lw), sorted(k[1:] for k in lw), len(wl), sorted(k[1:] for k in wl), len(same), len(oth)))
print("games %d, tracebacks + tled + exit + errors = %d" % (len(G), bad))
