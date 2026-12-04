"""TLE runs of our team in one decoded replay (tools/replay/decode.py --out X.json X.r26).
  python3 -I experiments/2026-12-04-perf/tlecheck.py X.json [A|B]
Prints our TLE turns, units with a TLE, most TLEs on one unit, the longest run of consecutive TLE rounds on one unit,
and result.max_exec_us."""
import collections
import json
import sys

d = json.load(open(sys.argv[1]))
team = sys.argv[2] if len(sys.argv) > 2 else "A"
ev = [e for e in d["events"] if len(e) > 3 and e[1] == "tle" and e[3] == team]
by = collections.defaultdict(list)
for e in ev:
    by[e[2]].append(e[0])
best = 0
for v in by.values():
    run = 1
    best = max(best, 1)
    for a, b in zip(v, v[1:]):
        run = run + 1 if b == a + 1 else 1
        best = max(best, run)
print("tle %d units %d max_per_unit %d longest_run %d max_exec %s" % (
    len(ev), len(by), max([len(v) for v in by.values()] or [0]), best, d["result"].get("max_exec_us")))
