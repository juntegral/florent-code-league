"""Task 1: download the 140 argument-9 server replays into scratch (holdout check on both team ids first, forbidden maps asserted absent).
  python3 -I experiments/2026-11-25-arg9-material/dl9.py"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common9 as common
gs, ops = common.load9()
assert all(not g["holdout"] for g in gs), [g["gid"] for g in gs if g["holdout"]]
assert all(g["map"] not in common.FORBID for g in gs)
os.makedirs(common.REPLAYS, exist_ok=True)
print("$ python3 -I experiments/2026-11-25-arg9-material/dl9.py")
have = miss = fail = 0
for g in gs:
    if os.path.isfile(g["path"]) and os.path.getsize(g["path"]) > 0:
        have += 1; continue
    ok, out = ops.fc.run(["match", "replay", g["match_id"], "--game", str(g["game"]), "--output", g["path"]])
    if ok and os.path.isfile(g["path"]): miss += 1
    else:
        fail += 1; print("EXIT 1 replay", g["gid"], out[:200])
print("games %d, already in scratch %d, downloaded %d, failed %d; holdout-flagged %d" % (len(gs), have, miss, fail, sum(1 for g in gs if g["holdout"])))
