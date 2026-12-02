#!/usr/bin/env python3
"""Drop from a job list the games already in result files (same US OPP MAP SEAT SEED).
  python3 -I todo127.py JOBS OUT RES [RES ...]"""
import json
import sys

jobs, out = sys.argv[1], sys.argv[2]
done = set()
for p in sys.argv[3:]:
    try:
        for l in open(p):
            r = json.loads(l)
            done.add((r["us"], r["opp"], r["map"], r["seat"], str(r["seed"])))
    except FileNotFoundError:
        pass
keep = [l for l in open(jobs).read().split("\n") if l.strip() and tuple(l.split()) not in done]
open(out, "w").write("\n".join(keep) + "\n")
print(len(keep))
