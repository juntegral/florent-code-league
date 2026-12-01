"""Check/download the 70 server replays of window v28 = PKG3 (holdout check on both team ids first, forbidden maps asserted absent,
filter by map BEFORE any download or decode). Already present files are kept. The v20 holdn window (35 games) is already in scratch.
  FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-arg12-material/dl28.py"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common28 as common
gs, ops = common.load28()
print("$ python3 -I experiments/2026-11-27-arg12-material/dl28.py")
print("pkg3 games %d" % len(gs))
assert all(not g["holdout"] for g in gs), [g["gid"] for g in gs if g["holdout"]]
assert all(g["map"] not in common.SEEN_FORBID for g in gs)
os.makedirs(common.REPLAYS, exist_ok=True)
have = miss = fail = 0
for g in gs:
    if os.path.isfile(g["path"]) and os.path.getsize(g["path"]) > 0:
        have += 1; continue
    ok, out = ops.fc.run(["match", "replay", g["match_id"], "--game", str(g["game"]), "--output", g["path"]])
    if ok and os.path.isfile(g["path"]): miss += 1
    else:
        fail += 1; print("EXIT 1 replay", g["gid"], out[:200])
print("games %d, already in scratch %d, downloaded %d, failed %d; holdout-flagged %d; forbidden-map games %d" % (len(gs), have, miss, fail, sum(1 for g in gs if g["holdout"]), sum(1 for g in gs if g["map"] in common.SEEN_FORBID)))
