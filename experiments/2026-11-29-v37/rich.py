import json, os, sys
sys.path.insert(0, "/home/user/florent-code-league/experiments/2026-11-29-server-v31v32")
import common
sys.path.insert(0, "/home/user/florent-code-league/experiments/2026-11-27-cut-count")
import cutlib as CL
H = common.holdout.Holdout()
rows = {json.loads(l)["gid"]: json.loads(l) for l in open(os.path.join(common.ROOT, "ops", "scoreboard_rows.jsonl"))}
for gid in sys.argv[1:]:
    r = rows[gid]; assert r["map"] not in common.FORBID and not H.why(r["match_id"], r["map"], common.OUR_ID)
    ctx = CL.Ctx(os.path.join(common.REPLAYS, gid + ".replay26")); rd = ctx.D["rounds"]; S = r["seat"]; E = "B" if S == "A" else "A"
    print(gid, r["map"], "seat", S, "keys", sorted(rd[0][S].keys()))
    for k in (1,5,10,15,20,30,40,60,80,100,150,200,300):
        if k < len(rd): print(" r%d" % k, {kk: rd[k][S][kk] for kk in rd[k][S] if not isinstance(rd[k][S][kk], (list, dict))})
    core = ctx.core[S]
    for x in sorted(ctx.life, key=lambda l: l["born"]):
        if x["kind"] in ("gunner","sentinel","launcher","spike","harvester") and min(CL.cheb((x["x"],x["y"]),q) for q in core) <= 8 and x["born"] < 120:
            print("  ", x["team"], x["kind"], x["born"], x.get("died"), (x["x"],x["y"]))
