"""v39 mechanism (2026-11-29): our buildings born before round N in the v35 server losses on one map (born:kind(x,y)-died),
holdout-filtered like experiments/2026-11-29-v37/vh.py.  python3 experiments/2026-11-29-v39/early.py MAP N"""
import json, os, sys
sys.path.insert(0, "/home/user/florent-code-league/experiments/2026-11-29-server-v31v32")
import common
sys.path.insert(0, "/home/user/florent-code-league/tools/replay")
import decode, graphfeat as G
H = common.holdout.Holdout()
L = json.load(open("/home/user/florent-code-league/experiments/2026-11-29-v35-losses/losses.json"))
rows = {json.loads(l)["gid"]: json.loads(l) for l in open(os.path.join(common.ROOT, "ops", "scoreboard_rows.jsonl"))}
for g in L:
    if g["map"] != sys.argv[1]: continue
    r = rows[g["gid"]]; assert r["map"] not in common.FORBID and not H.why(r["match_id"], r["map"], common.OUR_ID)
    D = decode.decode(os.path.join(common.REPLAYS, g["gid"] + ".replay26"), True); S = r["seat"]
    print(g["opp"], "seat", S)
    ev = []
    for l in D["lifetimes"]:
        if l["team"] == S and l["born"] < int(sys.argv[2]) and l["kind"] != "core":
            ev.append((l["born"], l["kind"][:4], (l["x"], l["y"]), l.get("died")))
    ev.sort()
    print("   ", " ".join("%d:%s%s-%s" % (b, k, p, d) for b, k, p, d in ev))
