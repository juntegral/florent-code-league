#!/usr/bin/env python3
"""arg11 count, part c follow-up: harvesters rebuilt on the tile of a spike-killed harvester of the same side (rows.jsonl.gz):
when (rounds after the death, after the killing spikes were gone), and their fate in the window (to r300): killed by spike
again, other cause, alive. Also: rebuilds made while an enemy spike still stood at Chebyshev 1 (spike_gone later than the
rebuild). Counts only.  Usage: python3 -I experiments/2026-11-26-arg11-count/rebuild_fate.py > rebuild_fate_log.txt"""
import gzip
import json
import os
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))


def q(v):
    v = sorted(x for x in v if x is not None)
    if not v:
        return "-"
    return "/".join(str(v[min(len(v) - 1, int(p * len(v)))]) for p in (0.25, 0.5, 0.75))


def main():
    print("$ python3 -I experiments/2026-11-26-arg11-count/rebuild_fate.py")
    S = defaultdict(list)
    for l in gzip.open(os.path.join(HERE, "rows.jsonl.gz"), "rt"):
        r = json.loads(l)
        if r["group"] == "a" and r["is_us"]:
            S["U"].append(r)
        if r["group"] == "b":
            S["T"].append(r)
    for k in ("U", "T"):
        n = 0
        fate = Counter()
        dt, life, gone_first = [], [], 0
        for r in S[k]:
            by = defaultdict(list)
            for h in r["harv"]:
                by[(h["x"], h["y"])].append(h)
            for h in r["harv"]:
                if h["cause"] != "spike" or h["after"]["rebuild"] is None:
                    continue
                nxt = min((x for x in by[(h["x"], h["y"])] if x["born"] > h["died"]), key=lambda x: x["born"])
                n += 1
                dt.append(nxt["born"] - h["died"])
                g = h["after"]["spike_gone"]
                if g is not None and g <= nxt["born"]:
                    gone_first += 1
                end = nxt["died"] if nxt["died"] is not None else min(300, r["rounds"] - 1)
                life.append(end - nxt["born"])
                fate["spike" if nxt["cause"] == "spike" else ("alive" if nxt["died"] is None else nxt["cause"])] += 1
        print("%s: rebuilds %d; rounds death->rebuild q1/med/q3 %s; killing spikes gone before the rebuild %d; fate %s; rounds lived in window q1/med/q3 %s" % (
            k, n, q(dt), gone_first, dict(fate), q(life)))
    print("EXIT 0")


if __name__ == "__main__":
    main()
