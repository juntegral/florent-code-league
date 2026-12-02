#!/usr/bin/env python3
"""v140 tables: per opponent x arm, us W / games (our seat), mean Ti us / them, the landed builder's fate (died by r20 /
on our mine), enemy spikes within Chebyshev 6 of our core by r150 (mean), our Ti collected at r100 (mean), harvesters
lost (mean); then the paired flips of each arm against REF (same opponent, map, seat, seed).
  python3 -I sum140.py RES.jsonl [RES ...] [--ref base] [--md]"""
import json
import sys
from collections import defaultdict


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    ref = sys.argv[sys.argv.index("--ref") + 1] if "--ref" in sys.argv else "base"
    if ref in args:
        args.remove(ref)
    rows = {}
    for f in args:
        for line in open(f):
            d = json.loads(line)
            if d.get("fail"):
                print("FAIL", d.get("us"), d.get("opp"), d.get("seed"), d.get("out", "")[-120:])
                continue
            rows[(d["us"], d["opp"], d["map"], d["seat"], int(d["seed"]))] = d
    g = defaultdict(list)
    for k, d in rows.items():
        g[(k[1], k[2], k[3], k[0])].append(d)
    print("| opp | map seat | arm | W | Ti us / them | landed dies r<=20 (mine) | enemy spikes c<=6 | Ti r100 | harv lost | "
          "tb / tle / pup err |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for key in sorted(g):
        L = g[key]
        n = len(L)
        w = sum(1 for d in L if d.get("us_w"))
        mean = lambda f: sum((d.get(f) or 0) for d in L) / n  # noqa: E731
        lz = [d.get("lz") for d in L if d.get("lz")]
        died = sum(1 for z in lz if z[2] is not None and z[2] <= 20)
        onmine = sum(1 for z in lz if z[3])
        esp = sum((d.get("esp") or [0])[0] for d in L) / n
        bad = (sum(d.get("tb", 0) for d in L), sum(d.get("tle", 0) for d in L), sum(d.get("pup_err", 0) for d in L))
        print("| %s | %s %s | %s | %d/%d | %.0f / %.0f | %d (%d) of %d | %.1f | %.0f | %.1f | %d / %d / %d |" % (
            key[0].replace("pup:", ""), key[1], key[2], key[3], w, n, mean("us_ti"), mean("op_ti"), died, onmine, len(lz),
            esp, mean("ti100"), mean("harv_lost"), *bad))
    print("\nflips vs %s (us W/L, paired):" % ref)
    arms = sorted({k[0] for k in rows} - {ref})
    for arm in arms:
        lw, wl, same, n = [], [], 0, 0
        for k, d in rows.items():
            if k[0] != arm:
                continue
            b = rows.get((ref,) + k[1:])
            if b is None:
                continue
            n += 1
            if b.get("us_w") and not d.get("us_w"):
                wl.append("%s s%d" % (k[1].replace("pup:", ""), k[4]))
            elif d.get("us_w") and not b.get("us_w"):
                lw.append("%s s%d" % (k[1].replace("pup:", ""), k[4]))
            if (b.get("us_w"), b.get("turns"), b.get("us_ti"), b.get("op_ti")) == \
                    (d.get("us_w"), d.get("turns"), d.get("us_ti"), d.get("op_ti")):
                same += 1
        print("- %s: %d pairs, L->W %d, W->L %d, identical %d. W->L: %s. L->W: %s" % (arm, n, len(lw), len(wl), same,
                                                                                ", ".join(wl) or "-", ", ".join(lw) or "-"))


if __name__ == "__main__":
    main()
