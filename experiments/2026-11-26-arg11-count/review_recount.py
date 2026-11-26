#!/usr/bin/env python3
"""Review of argument 11 (independent reviewer, 2026-11-26): recounts from rows.jsonl.gz only (no decode).
  1. our / T spike-killed Ti harvesters (<= r150): age of the first adjacent spike <= 2k (k = free10) and <= 10
  2. Ti harvesters born <= r140: share with an enemy spike placed at Chebyshev 1 after birth+10, by free10 (0..7)
  3. M2's firing (tables.py section 7's definition) for Ti tiles only, and with our builder beside
Usage: python3 -I experiments/2026-11-26-arg11-count/review_recount.py > review_recount_log.txt"""
import gzip
import json
import os
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    print("$ python3 -I experiments/2026-11-26-arg11-count/review_recount.py")
    S = {"U": [], "U20": [], "W": [], "T": []}
    for l in gzip.open(os.path.join(HERE, "rows.jsonl.gz"), "rt"):
        r = json.loads(l)
        if r["rounds"] <= 150:
            continue
        if r["is_us"] and r["group"] == "a":
            S["U"].append(r)
            if (r["version"] or 0) >= 20:
                S["U20"].append(r)
        if r["is_us"] and r["window"]:
            S["W"].append(r)
        if r["group"] == "b":
            S["T"].append(r)
    print("## 1-2")
    for k, ss in S.items():
        kill = [h for r in ss for h in r["harv"] if h["ti"] and h["cause"] == "spike" and h["died"] <= 150 and h.get("first_adj")]
        age = [h["first_adj"]["born"] - h["born"] for h in kill]
        a2k = sum(1 for h, a in zip(kill, age) if a <= 2 * h["free10"])
        a10 = sum(1 for a in age if a <= 10)
        print("%s: killed Ti <= r150 %d; first adjacent spike age <= 2k %d (%.0f%%), <= 10 %d (%.0f%%)" % (
            k, len(kill), a2k, 100.0 * a2k / len(kill), a10, 100.0 * a10 / len(kill)))
        by, ex = Counter(), Counter()
        for r in ss:
            for h in r["harv"]:
                if not h["ti"] or h["born"] > 140:
                    continue
                f = min(h["free10"], 7)
                by[f] += 1
                if h.get("first_adj") and h["first_adj"]["born"] >= h["born"] + 10:
                    ex[f] += 1
        print("  exposure after birth+10 by free10: " + ", ".join("%d: %d/%d (%.0f%%)" % (f, ex[f], by[f], 100.0 * ex[f] / by[f]) for f in sorted(by)))
    print("## 3 (M2, Ti only)")
    for k in ("U", "U20", "W"):
        ss = S[k]
        n = len(ss)
        for ti in (False, True):
            a, b = [], []
            for r in ss:
                x = y = 0
                for h in r["harv"]:
                    if h["cause"] != "spike" or h["died"] > 150 or (ti and not h["ti"]):
                        continue
                    af = h["after"]
                    if af["spike_gone"] is None or af["spike_gone"] > 150 or af["rebuild"] is not None:
                        continue
                    x += 1
                    if af["builder_beside_after_gone"] is not None and af["builder_beside_after_gone"] <= 150:
                        y += 1
                a.append(x)
                b.append(y)
            print("%s %s: per game %.2f (games >= 1: %d/%d); builder beside %.2f (games >= 1: %d/%d)" % (
                k, "Ti only" if ti else "all", sum(a) / n, sum(1 for v in a if v), n, sum(b) / n, sum(1 for v in b if v), n))
    print("EXIT 0")


if __name__ == "__main__":
    main()
