"""FOLD20 vs BASE20 on the 35 fold server games (same puppet, seat, seed): per game the first fold start (DL strike/fold/fold_start of
the FOLD20 rerun) and the first round the two local games differ (store included, and entities/team numbers only), so that the
"store differs before the fold fires" games (the 14/16 of the argument-9 material, whose first split was the heartbeat bits) can be
counted again. The pair is a counterfactual only up to the first start: after it the two games are different games.
  python3 -I experiments/2026-11-25-build-b1e3fix/foldcmp.py"""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "2026-11-25-arg9-material"))
import common9 as common
import branch

HERE = os.path.dirname(os.path.abspath(__file__)); W = os.path.join(common.SCRATCH, "b1e3fix")
def rows(p): return branch.state_rows(p)[0]
def first(a, b, store):
    for i in range(min(len(a), len(b))):
        if a[i]["ents"] != b[i]["ents"] or any(a[i][t] != b[i][t] for t in "AB") or (store and a[i]["comm"] != b[i]["comm"]):
            return i
    return None
gs, _ = common.load9()
n_fold = n_store_first = n_ent_first_before = n_same = 0
for g in sorted([g for g in gs if g["arm"] == "fold"], key=lambda g: (g["map"], g["team"])):
    gid = g["gid"]
    run = json.load(open(os.path.join(HERE, "runs_fold", gid + ".json")))
    starts = [d[1] for d in run["dl"] if d[5] == "strike" and d[6] == "fold" and d[7] == "fold_start"]
    f = rows(os.path.join(W, "fold", gid, "local.replay26")); b = rows(os.path.join(W, "foldbase", gid, "local.replay26"))
    da, dn = first(f, b, True), first(f, b, False)
    s0 = min(starts) if starts else None
    if s0 is not None:
        n_fold += 1
        # the first split of the two games is before the first start and is the store only
        if da is not None and da < s0 and (dn is None or dn >= s0 - 0):
            n_store_first += 1
        if dn is not None and dn < s0:
            n_ent_first_before += 1
    if da is None:
        n_same += 1
    print("%-9s %-8s %s first_start=%-5s FOLD20-vs-BASE20 first split: all=%-5s entities/teams=%s" % (g["team"][:9], g["map"], g["seat"], s0, da, dn))
print("games with a fold start: %d; of them the first split is store-only and earlier than the start: %d; an entity/team split before the first start: %d; games identical to BASE20 throughout: %d" % (n_fold, n_store_first, n_ent_first_before, n_same))
