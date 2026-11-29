"""Download the replays of common.load() (not held out) to scratch, 4 at a time.  python3 -I dl.py [v31 v32 ...]"""
import sys, os
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common
vs = [int(a[1:]) for a in sys.argv[1:]] or list(common.ARMS)
gs, ops = common.load()
gs = [g for g in gs if g["version"] in vs]
print("games", len(gs), "held-out", sum(1 for g in gs if g["holdout"]))
os.makedirs(common.REPLAYS, exist_ok=True)
gs = [g for g in gs if not g["holdout"]]
def one(g):
    if os.path.isfile(g["path"]) and os.path.getsize(g["path"]) > 0:
        return "have"
    ok, out = ops.fc.run(["match", "replay", g["match_id"], "--game", str(g["game"]), "--output", g["path"]])
    return "ok" if ok and os.path.isfile(g["path"]) else "EXIT 1 %s %s" % (g["gid"], out[:120])
with ThreadPoolExecutor(4) as ex:
    res = list(ex.map(one, gs))
from collections import Counter
print(Counter(r.split()[0] + (" " + r.split()[1] if r.startswith("EXIT") else "") for r in res))
for r in res:
    if r.startswith("EXIT"): print(r)
