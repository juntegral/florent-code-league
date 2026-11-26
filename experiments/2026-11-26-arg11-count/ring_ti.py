#!/usr/bin/env python3
"""arg11 count: the ring part restricted to titanium harvesters (the lever is titanium, lever-count README), per game of our
side (U, U20, W; sides that reached r150): rings that would start (Ti harvester born <= r150 with free ring tiles at
birth+10, i.e. after its chain had ten rounds), mines they would need (free tiles at birth+10), and how many of our
spike-killed Ti harvesters (<= r150) had their first adjacent spike on a tile free at birth (covered by a ring then).
Also by opponent for U20 + W. Usage: python3 -I experiments/2026-11-26-arg11-count/ring_ti.py > ring_ti_log.txt"""
import gzip, json, os
from collections import defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
def mean(v):
    v = list(v); return sum(v) / len(v) if v else float("nan")
def main():
    print("$ python3 -I experiments/2026-11-26-arg11-count/ring_ti.py")
    S = defaultdict(list)
    for l in gzip.open(os.path.join(HERE, "rows.jsonl.gz"), "rt"):
        r = json.loads(l)
        if not r["is_us"] or r["rounds"] <= 150:
            continue
        if r["group"] == "a":
            S["U"].append(r)
            if (r["version"] or 0) >= 20:
                S["U20"].append(r)
        if r["window"]:
            S["W"].append(r)
    for k in ("U", "U20", "W"):
        ss = S[k]
        rings = [sum(1 for h in r["harv"] if h["ti"] and h["born"] <= 150 and h["free10"] > 0) for r in ss]
        mines = [sum(h["free10"] for h in r["harv"] if h["ti"] and h["born"] <= 150) for r in ss]
        kill = [h for r in ss for h in r["harv"] if h["ti"] and h["cause"] == "spike" and h["died"] <= 150]
        cov = sum(1 for h in kill if h.get("first_adj") and h["first_adj"]["tile_free_at_birth"])
        kpg = [sum(1 for h in r["harv"] if h["ti"] and h["cause"] == "spike" and h["died"] <= 150) for r in ss]
        print("%s: games %d; Ti rings per game %.2f (games >= 1: %d); mines per game %.2f; spike-killed Ti harvesters <= r150 per game %.2f, first adjacent spike on a tile free at birth %d/%d" % (
            k, len(ss), mean(rings), sum(1 for x in rings if x), mean(mines), mean(kpg), cov, len(kill)))
    by = defaultdict(list)
    for r in S["U20"] + S["W"]:
        by[r["opp_name"]].append(r)
    print("by opponent (U20 + W, a window game counted once per set it is in): rings/game, spike-killed Ti harvesters/game")
    for o, v in sorted(by.items(), key=lambda kv: -len(kv[1])):
        print("- %s (%d): %.2f, %.2f" % (o, len(v), mean(sum(1 for h in r["harv"] if h["ti"] and h["born"] <= 150 and h["free10"] > 0) for r in v),
                                        mean(sum(1 for h in r["harv"] if h["ti"] and h["cause"] == "spike" and h["died"] <= 150) for r in v)))
    print("EXIT 0")
main()
