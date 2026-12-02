"""python3 -I sealsum.py SEAL.jsonl [--by res|mapseat|opp]: share of sampled rounds (every 10) in which builders of the side
are outside the core's walk region and one building of the side opens it (own seal), only an enemy building does, or no
single building; games with any own seal; own kinds that open it."""
import json, sys
from collections import defaultdict, Counter

rows = [json.loads(l) for l in open(sys.argv[1])]
rows = [r for r in rows if "error" not in r]
by = sys.argv[sys.argv.index("--by") + 1] if "--by" in sys.argv else None
g = defaultdict(list)
for r in rows:
    if by == "res":
        k = {1.0: "usW", 0.0: "usL", 0.5: "T"}[r["us"]]
    elif by == "mapseat":
        k = "%s %s" % (r["map"], r["side"] if r.get("who") != "opp" else ("B" if r["side"] == "A" else "A"))
    elif by == "opp":
        k = r["opp"]
    else:
        k = "all"
    g[k].append(r)
print("| group | games | samples | own seal | enemy seal | other | games with own seal | own kinds |")
print("|---|---|---|---|---|---|---|---|")
for k in sorted(g):
    rs = g[k]
    s = sum(r["samples"] for r in rs)
    kc = Counter()
    for r in rs:
        kc.update(r["own_kinds"])
    print("| %s | %d | %d | %.3f | %.3f | %.3f | %d | %s |" % (
        k, len(rs), s, sum(r["own_seal"] for r in rs) / max(1, s), sum(r["enemy_seal"] for r in rs) / max(1, s),
        sum(r["other_seal"] for r in rs) / max(1, s), sum(1 for r in rs if r["own_seal"]), dict(kc.most_common(5))))
