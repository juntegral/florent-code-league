"""v87 paired-seed summary of gauntlet res.jsonl files: per cell, wins / games and mean Ti us / them per arm, and the
flips of each arm against the base arm on the same (cell, seed).
  python3 -I summ87.py BASE DIR_BASE ARM:DIR ...      (DIR/res.jsonl from experiments/2026-11-30-gauntlet/run.py)"""
import collections
import json
import sys


def load(d):
    out = {}
    for ln in open(d + "/res.jsonl"):
        j = json.loads(ln)
        out[(j["cell"], j["seed"])] = j
    return out


base_name, base_dir = sys.argv[1], sys.argv[2]
arms = [(base_name, load(base_dir))] + [(a.split(":")[0], load(a.split(":")[1])) for a in sys.argv[3:]]
cells = sorted({c for _, R in arms for c, _ in R})
print("| cell | " + " | ".join(n for n, _ in arms) + " |")
print("|---|" + "---|" * len(arms))
tot = collections.Counter()
for c in cells:
    row = []
    for n, R in arms:
        g = [j for (cc, s), j in R.items() if cc == c]
        w = sum(1 for j in g if j["winner"] == "us")
        tot[(n, "w")] += w
        tot[(n, "g")] += len(g)
        mu = sum(j["ti_us"] or 0 for j in g) / max(1, len(g))
        mt = sum(j["ti_them"] or 0 for j in g) / max(1, len(g))
        cd = sum(1 for j in g if j["cond"] == "core_destroyed")
        row.append("%d/%d, %d / %d%s" % (w, len(g), mu, mt, " (core %d)" % cd if cd else ""))
    print("| %s | %s |" % (c, " | ".join(row)))
print("| **sum** | " + " | ".join("%d/%d" % (tot[(n, "w")], tot[(n, "g")]) for n, _ in arms) + " |")
B = arms[0][1]
for n, R in arms[1:]:
    lw = [k for k in R if k in B and B[k]["winner"] != "us" and R[k]["winner"] == "us"]
    wl = [k for k in R if k in B and B[k]["winner"] == "us" and R[k]["winner"] != "us"]
    print("%s vs %s: L->W %d, W->L %d %s" % (n, base_name, len(lw), len(wl), sorted(wl)))
