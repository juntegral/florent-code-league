#!/usr/bin/env python3
"""Pre-registered scene comparison (PREREG.md 2): base vs fixed bot over the held-out server scenes.

  python3 -I experiments/2026-12-11-exp-a/scene_summary.py BASE/res.jsonl HEAD/res.jsonl

Per scene: mean over seeds of survival = min(core death, T) - R. Paired by scene: sign test and Wilcoxon signed-rank
(two-sided, normal approximation with tie correction; zero differences dropped). Also: (scene, seed) games alive at
T, core destroyed at all, mean core HP at T, TLE / traceback totals, by opponent."""
import json
import math
import sys
from collections import defaultdict


def load(p):
    d = defaultdict(dict)
    for line in open(p):
        r = json.loads(line)
        if "error" in r:
            continue
        d[r["scene"]][r["seed"]] = r
    return d


def wilcoxon(diffs):
    x = [v for v in diffs if v != 0]
    n = len(x)
    if n == 0:
        return 0.0, 1.0, 0
    order = sorted(range(n), key=lambda i: abs(x[i]))
    ranks = [0.0] * n
    i = 0
    ties = 0.0
    while i < n:
        j = i
        while j + 1 < n and abs(x[order[j + 1]]) == abs(x[order[i]]):
            j += 1
        rk = (i + j) / 2.0 + 1
        for k in range(i, j + 1):
            ranks[order[k]] = rk
        t = j - i + 1
        ties += t ** 3 - t
        i = j + 1
    wp = sum(rk for rk, v in zip(ranks, x) if v > 0)
    mu = n * (n + 1) / 4.0
    sd = math.sqrt(n * (n + 1) * (2 * n + 1) / 24.0 - ties / 48.0)
    z = (wp - mu) / sd if sd else 0.0
    p = math.erfc(abs(z) / math.sqrt(2))
    return z, p, n


def sign_p(a, b):
    n = a + b
    if n == 0:
        return 1.0
    k = max(a, b)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k, n + 1)) / 2.0 ** n)


def main():
    B, H = load(sys.argv[1]), load(sys.argv[2])
    scenes = sorted(set(B) & set(H))
    diffs, rows = [], []
    tot = {"B": defaultdict(float), "H": defaultdict(float)}
    for s in scenes:
        seeds = sorted(set(B[s]) & set(H[s]))
        if not seeds:
            continue
        sb = [B[s][k]["survival"] for k in seeds]
        sh = [H[s][k]["survival"] for k in seeds]
        mb, mh = sum(sb) / len(sb), sum(sh) / len(sh)
        diffs.append(mh - mb)
        rows.append((s, B[s][seeds[0]]["opp"], len(seeds), mb, mh))
        for tag, D in (("B", B), ("H", H)):
            for k in seeds:
                r = D[s][k]
                tot[tag]["games"] += 1
                tot[tag]["alive_T"] += bool(r["alive_at_T"])
                tot[tag]["destroyed"] += r["death"] is not None
                tot[tag]["hp_T"] += r["hp_T"] or 0
                tot[tag]["surv"] += r["survival"]
                tot[tag]["tle"] += r.get("tle", 0)
                tot[tag]["tb"] += r.get("tb", 0)
    up = sum(1 for d in diffs if d > 0)
    dn = sum(1 for d in diffs if d < 0)
    z, p, n = wilcoxon(diffs)
    print("scenes %d: head longer %d, shorter %d, equal %d; sign p = %.4f; Wilcoxon z = %+.2f p = %.4f (n = %d)"
          % (len(diffs), up, dn, len(diffs) - up - dn, sign_p(up, dn), z, p, n))
    print("mean survival difference (head - base) per scene: %+.2f rounds" % (sum(diffs) / len(diffs)))
    for tag, name in (("B", "base"), ("H", "head")):
        t = tot[tag]
        print("%s: games %d, alive at T %d, core destroyed %d, mean survival %.1f, mean HP at T %.1f, tle %d, tb %d"
              % (name, t["games"], t["alive_T"], t["destroyed"], t["surv"] / t["games"], t["hp_T"] / t["games"],
                 t["tle"], t["tb"]))
    by = defaultdict(list)
    for s, o, n_, mb, mh in rows:
        by[o].append(mh - mb)
    for o, v in sorted(by.items()):
        print("  %-12s scenes %2d mean diff %+.2f up %d down %d" % (o, len(v), sum(v) / len(v), sum(1 for d in v if d > 0),
                                                                sum(1 for d in v if d < 0)))
    print("per scene (base, head mean survival):")
    for s, o, n_, mb, mh in rows:
        print("  %-28s %-12s seeds %d  %6.1f %6.1f  %+6.1f" % (s, o, n_, mb, mh, mh - mb))


if __name__ == "__main__":
    main()
