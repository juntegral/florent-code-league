"""v88 summary of puppet panels: per cell, wins / games and mean Ti us / them (core-kill rounds for losses), and paired
flips (same cell, same seed) against the base arm.
  python3 -I summ88.py BASE NAME:RESJSONL [NAME:RESJSONL ...]    (BASE is one of the NAMEs)"""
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
        d[(j["cell"], j["seed"])] = j
    arms[n] = d
cells = sorted({c for d in arms.values() for c, s in d})
print("| cell | " + " | ".join(arms) + " |")
print("|---|" + "---|" * len(arms))
tot = collections.Counter()
for c in cells:
    row = []
    for n, d in arms.items():
        g = [j for (cc, s), j in sorted(d.items()) if cc == c]
        if not g:
            row.append("-")
            continue
        w = sum(j["winner"] == "us" for j in g)
        tot[n, "w"] += w
        tot[n, "n"] += len(g)
        ck = [j["turns"] for j in g if j["winner"] != "us" and j["cond"] == "core_destroyed"]
        row.append("%d/%d %d/%d%s" % (w, len(g), sum(j["ti_us"] for j in g) / len(g), sum(j["ti_them"] for j in g) / len(g),
                                      (" lostcore r%d" % min(ck)) if ck else ""))
    print("| %s | %s |" % (c, " | ".join(row)))
print("| total | " + " | ".join("%d/%d" % (tot[n, "w"], tot[n, "n"]) for n in arms) + " |")
B = arms[base]
for n, d in arms.items():
    if n == base:
        continue
    lw = [k for k in d if k in B and B[k]["winner"] != "us" and d[k]["winner"] == "us"]
    wl = [k for k in d if k in B and B[k]["winner"] == "us" and d[k]["winner"] != "us"]
    errs = sum(j.get("pup_err", 0) + j.get("our_tb", 0) + j.get("our_tle", 0) for j in d.values())
    print("%s vs %s: L->W %d, W->L %d %s | err+tb+tle %d" % (n, base, len(lw), len(wl), sorted(wl), errs))
