#!/usr/bin/env python3
"""Episodes of pattern.py with a spike of mine beside both B and S: rounds from its build to the episode end, and the end,
against the rounds held before it (docs/build-v130-side-spike-2026-12-02.md 1.3).  python3 -I after_both.py pattern_all.jsonl"""
import json
import sys
from collections import defaultdict

out = defaultdict(list)
for l in open(sys.argv[1]):
    r = json.loads(l)
    if r.get("none") or "err" in r or r["cS"] > 8 or r["heals"] < 1 or r["opp"] not in ("TF", "Clankers"):
        continue
    bs = [x[0] for x in r["our_spikes_r"] if x[2] == "both"]
    if not bs:
        continue
    b = min(bs)
    out[r["opp"]].append((max(0, b - r["r0"]), r["r1"] - b, r["end"]))
for o, v in out.items():
    before = sorted(x[0] for x in v)
    after = sorted(x[1] for x in v)
    n = len(v)

    def q(a, f):
        return a[int(f * (n - 1))]
    e = defaultdict(list)
    for x in v:
        e[x[2]].append(x[1])
    print("%s n=%d  before build: median %d (q25 %d, q75 %d)  after build: median %d (q25 %d, q75 %d)" % (
        o, n, q(before, .5), q(before, .25), q(before, .75), q(after, .5), q(after, .25), q(after, .75)))
    for k, a in sorted(e.items()):
        a.sort()
        print("   end %-12s %3d  after-build median %d" % (k, len(a), a[len(a) // 2]))
