"""v88 rungames summary: per arm, the arm's wins per opponent (the arm sits in the seat it is named in), mean Ti arm/opp,
and paired flips (same map, seed, opponent, seat) against the base arm; tracebacks / tled / V3 errors.
  python3 -I summrg.py BASE NAME:RG.jsonl ..."""
import collections
import json
import sys

base = sys.argv[1]
arms = {}
for a in sys.argv[2:]:
    n, p = a.split(":", 1)
    d = {}
    for ln in open(p):
        j = json.loads(ln)
        if j["A"] == j["B"]:
            continue
        seat = "A" if j["A"] == n else "B"
        opp = j["B"] if seat == "A" else j["A"]
        d[(j["map"], opp, seat, j["seed"])] = (j["winner"] == seat, j["ti" + seat], j["ti" + ("B" if seat == "A" else "A")],
                                                j["turns"], j["tracebacks"] + sum(j["tled"].values()) + len(j["errors"]))
    arms[n] = d
keys = sorted({k[:3] for d in arms.values() for k in d})
print("| map opp seat | " + " | ".join(arms) + " |")
print("|---|" + "---|" * len(arms))
for k in keys:
    row = []
    for n, d in arms.items():
        g = [v for kk, v in d.items() if kk[:3] == k]
        row.append("%d/%d %d/%d" % (sum(v[0] for v in g), len(g), sum(v[1] for v in g) / max(1, len(g)),
                                    sum(v[2] for v in g) / max(1, len(g))) if g else "-")
    print("| %s | %s |" % (" ".join(k), " | ".join(row)))
B = arms[base]
for n, d in arms.items():
    if n == base:
        continue
    lw = sorted(k for k in d if k in B and not B[k][0] and d[k][0])
    wl = sorted(k for k in d if k in B and B[k][0] and not d[k][0])
    same = sum(1 for k in d if k in B and d[k][:4] == B[k][:4])
    print("%s vs %s: L->W %d %s, W->L %d %s, identical %d/%d, err %d" % (n, base, len(lw), lw, len(wl), wl, same, len(d),
                                                                        sum(v[4] for v in d.values())))
