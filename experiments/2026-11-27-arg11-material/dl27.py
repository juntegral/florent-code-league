"""Check/download the 35 server replays of window v27 = PKG2 and the 35 v20 holdn replays (argument 9) into scratch (holdout check on both
team ids first, forbidden maps asserted absent, filter by map BEFORE any download or decode). Already present files are kept.
  FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-arg11-material/dl27.py"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common27 as common
gs, ops = common.load27()
g9, _ = common.c9.load9()
g9 = [g for g in g9 if g["arm"] == "holdn"]
print("$ python3 -I experiments/2026-11-27-arg11-material/dl27.py")
print("pkg2 games %d, holdn games %d" % (len(gs), len(g9)))
allg = gs + g9
assert all(not g["holdout"] for g in allg), [g["gid"] for g in allg if g["holdout"]]
assert all(g["map"] not in common.SEEN_FORBID for g in allg)
os.makedirs(common.REPLAYS, exist_ok=True)
have = miss = fail = 0
for g in allg:
    if os.path.isfile(g["path"]) and os.path.getsize(g["path"]) > 0:
        have += 1; continue
    ok, out = ops.fc.run(["match", "replay", g["match_id"], "--game", str(g["game"]), "--output", g["path"]])
    if ok and os.path.isfile(g["path"]): miss += 1
    else:
        fail += 1; print("EXIT 1 replay", g["gid"], out[:200])
print("games %d, already in scratch %d, downloaded %d, failed %d; holdout-flagged %d; forbidden-map games %d" % (len(allg), have, miss, fail, sum(1 for g in allg if g["holdout"]), sum(1 for g in allg if g["map"] in common.SEEN_FORBID)))
