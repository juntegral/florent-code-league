"""Paired summary of safety93.py / safety92.py output: before (first bot) vs after (second bot), same games.
  python3 -I summ93.py RES.jsonl BEFORE_TAG AFTER_TAG   (tags: the up-folder names, e.g. up1 up2)"""
import collections, json, sys
rows = [json.loads(l) for l in open(sys.argv[1])]
b, a = sys.argv[2], sys.argv[3]
by = {(r["bot"].split("/")[-2],) + (r["map"], r["opp"], r["seat"], r["seed"]): r for r in rows}
flips = collections.Counter()
same = n = prob = 0
cells = collections.defaultdict(list)
for k, r in by.items():
    if k[0] != a:
        continue
    o = by.get((b,) + k[1:])
    if not o:
        continue
    n += 1
    if (o.get("winner"), o.get("turns"), o.get("us"), o.get("them")) == (r.get("winner"), r.get("turns"), r.get("us"), r.get("them")):
        same += 1
    else:
        flips[(k[1], k[2], k[3], o.get("winner"), r.get("winner"))] += 1
    cells[(k[1], k[2], k[3])].append((r.get("winner"), tuple(r.get("us") or ()), tuple(r.get("them") or ())))
    prob += bool(r.get("tb") or r.get("tle") or r.get("err"))
print("pairs", n, "identical", same, "problems(after)", prob)
for k, v in sorted(flips.items()):
    print("changed", k, v)
for k, v in sorted(cells.items()):
    w = collections.Counter(x[0] for x in v)
    print(k, dict(w), sorted(set((x[1], x[2]) for x in v))[:2])
