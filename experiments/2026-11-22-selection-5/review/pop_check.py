#!/usr/bin/env python3
"""Review O3: who are the 47 top8 rows of the current policy (v11, v4d) in S5/scan5_games.jsonl, and how many of them are
the band rows (also_band). Review O10: lines of experiments/2026-11-21-v12-local/*.txt that name lofoten or samso.
No replay is opened.
  python3 -I experiments/2026-11-22-selection-5/review/pop_check.py > experiments/2026-11-22-selection-5/review/pop_check.txt"""
import collections
import glob
import json
import os
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
R = [json.loads(l) for l in open(os.path.join(HERE, "..", "scan5_games.jsonl"))]
print("$ python3 -I experiments/2026-11-22-selection-5/review/pop_check.py")
T = [r for r in R if r["pop"] == "top8" and r["tag"] in ("v11", "v4d")]
print("top8 current-policy rows %d: %s" % (len(T), sorted(collections.Counter((r["opp"], r["also_band"]) for r in T).items())))
pl = [r for r in T if r["placed"]["vis"][0] + r["placed"]["out"][0] > 0]
print("  with in-reach placements %d: %s; also band rows %d" % (len(pl), sorted(collections.Counter(r["opp"] for r in pl).items()),
      sum(r["also_band"] for r in pl)))
og = [r for r in T if any(not t[3] for t in r["touch"])]
print("  with an out-of-vision touch spike %d: %s; also band rows %d" % (len(og), sorted(collections.Counter(r["opp"] for r in og).items()),
      sum(r["also_band"] for r in og)))
top5 = {"we eat rocks", "Merch Trader", "Cookie SE", "AlphaDuck", "O(1)"}   # ops/gauntlets.json top5_holdout teams
print("  rows against the top5_holdout teams: %d" % sum(1 for r in T if r["opp"] in top5))
print("\n== experiments/2026-11-21-v12-local/*.txt lines naming lofoten or samso")
for f in sorted(glob.glob(os.path.join(ROOT, "experiments", "2026-11-21-v12-local", "*.txt"))):
    n = sum(1 for l in open(f, errors="replace") if "lofoten" in l or "samso" in l)
    if n:
        print("  %-28s %d" % (os.path.basename(f), n))
print("EXIT lines: none")
