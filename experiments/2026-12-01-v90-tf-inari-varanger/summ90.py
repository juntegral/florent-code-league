"""Paired summary of safety90.py output: per (map, opp, seat) the baseline's and the candidate's wins over the same seeds,
flips both ways, and the distinct (our tiebreak numbers, win condition) values.
  python3 -I summ90.py SAFE.jsonl BASE_SUFFIX NEW_SUFFIX"""
import collections, json, sys
rows = [json.loads(l) for l in open(sys.argv[1])]
bs, ns = sys.argv[2], sys.argv[3]
key = lambda r: (r["map"], r["opp"], r["seat"], r["seed"])  # noqa: E731
B = {key(r): r for r in rows if r["bot"].endswith(bs)}
N = {key(r): r for r in rows if r["bot"].endswith(ns)}
agg = collections.defaultdict(lambda: [0, 0, 0, 0, set(), set(), 0])
bad = [r for r in rows if r.get("err") or r.get("tb") or r.get("tle")]
for k in sorted(N):
    b, n = B[k], N[k]
    a = agg[k[:3]]
    a[0] += b.get("winner") == "us"
    a[1] += n.get("winner") == "us"
    a[2] += b.get("winner") == "us" and n.get("winner") != "us"
    a[3] += b.get("winner") != "us" and n.get("winner") == "us"
    a[4].add((tuple(b.get("us", ())), b.get("cond")))
    a[5].add((tuple(n.get("us", ())), n.get("cond")))
    a[6] += 1
print("games", len(rows), "errors/tracebacks/tle rows", len(bad))
for k, a in sorted(agg.items()):
    print("%-9s %-6s %s  base %d/%d  new %d/%d  W->L %d  L->W %d  base %s  new %s" % (
        k[0], k[1], k[2], a[0], a[6], a[1], a[6], a[2], a[3], sorted(a[4])[:2], sorted(a[5])[:2]))
