"""v125 tables: per opponent and arm (us terms, hallands B): W/n, mean connected harvesters r60 / r100, harvesters alive
r100, harvesters built by r100, Ti collected r100 / r200 / end; and the flips against the base (same opponent and seed).
Later files win for the same game. TLE / Traceback totals per arm.
  python3 -I summ125.py BASE RES.jsonl [RES.jsonl ...] [--arms A,B,..] [--seeds 1-6]"""
import json
import sys
from collections import defaultdict


def mean(v):
    v = [x for x in v if x is not None]
    return "%.1f" % (sum(v) / len(v)) if v else "-"


def meani(v):
    v = [x for x in v if x is not None]
    return "%d" % round(sum(v) / len(v)) if v else "-"


def main():
    a = sys.argv[1:]
    base = a[0]
    arms = sel = None
    files = []
    i = 1
    while i < len(a):
        if a[i] == "--arms":
            arms = a[i + 1].split(",")
            i += 2
        elif a[i] == "--seeds":
            lo, hi = map(int, a[i + 1].split("-"))
            sel = set(range(lo, hi + 1))
            i += 2
        else:
            files.append(a[i])
            i += 1
    g = {}
    for f in files:
        for line in open(f):
            d = json.loads(line)
            if d.get("fail"):
                continue
            if sel and int(d["seed"]) not in sel:
                continue
            g[(d["us"], d["opp"], int(d["seed"]))] = d
    us = sorted({k[0] for k in g}, key=lambda u: (u != base, u))
    if arms:
        us = [u for u in us if u == base or u in arms]
    opps = sorted({k[1] for k in g})
    print("| opp | arm | W/n | c60 | c100 | h100 | built<=r100 | Ti r100 | Ti r200 | Ti end | flips v base |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    flips = defaultdict(lambda: [0, 0])
    for o in opps:
        for u in us:
            rs = [g[k] for k in g if k[0] == u and k[1] == o]
            if not rs:
                continue
            w = sum(1 for r in rs if r.get("us_w"))
            fl = []
            if u != base:
                for r in rs:
                    b = g.get((base, o, int(r["seed"])))
                    if b is None:
                        continue
                    if b.get("us_w") and not r.get("us_w"):
                        fl.append("W->L s%d" % r["seed"])
                        flips[u][1] += 1
                    elif r.get("us_w") and not b.get("us_w"):
                        fl.append("L->W s%d" % r["seed"])
                        flips[u][0] += 1
            print("| %s | %s | %d/%d | %s | %s | %s | %s | %s | %s | %s | %s |" % (
                o.replace("pup:", ""), u, w, len(rs), mean([r.get("c60") for r in rs]), mean([r.get("c100") for r in rs]),
                mean([r.get("h100") for r in rs]), mean([len(r.get("hb", [])) for r in rs if "hb" in r]),
                meani([(r.get("ti") or [None] * 3)[0] for r in rs]), meani([(r.get("ti") or [None] * 3)[1] for r in rs]),
                meani([(r.get("ti") or [None] * 3)[2] for r in rs]), ", ".join(fl)))
    print()
    for u in us:
        rs = [g[k] for k in g if k[0] == u]
        print("%s: games %d, W %d, L->W %d, W->L %d, TLE turns %d, Tracebacks %d" % (
            u, len(rs), sum(1 for r in rs if r.get("us_w")), flips[u][0], flips[u][1], sum(r.get("tle", 0) for r in rs),
            sum(r.get("tb", 0) for r in rs)))


if __name__ == "__main__":
    main()
