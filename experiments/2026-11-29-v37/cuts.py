import json, os, sys
sys.path.insert(0, "/home/user/florent-code-league/experiments/2026-11-29-server-v31v32")
import common
sys.path.insert(0, "/home/user/florent-code-league/experiments/2026-11-27-cut-count")
import cutlib as CL
H = common.holdout.Holdout()
L = json.load(open("/home/user/florent-code-league/experiments/2026-11-29-v35-losses/losses.json"))
rows = {json.loads(l)["gid"]: json.loads(l) for l in open(os.path.join(common.ROOT, "ops", "scoreboard_rows.jsonl"))}
from collections import Counter
dd = Counter()
for g in L:
    r = rows[g["gid"]]; assert r["map"] not in common.FORBID and not H.why(r["match_id"], r["map"], common.OUR_ID)
    ctx = CL.Ctx(os.path.join(common.REPLAYS, g["gid"] + ".replay26")); S = r["seat"]; E = CL.other(S); core = ctx.core[S]
    cd = lambda p: min(CL.cheb(p, q) for q in core)
    ev = []
    for l in ctx.life:
        if l["team"] == S and l["kind"] in ("conveyor", "splitter", "harvester") and l["died"] is not None and l["died"] < 100:
            c = ctx.cause(l["died"], l["id"], S, l["x"], l["y"])
            if c in ("spike", "builder", "turret"):
                ev.append((l["died"], l["kind"][:4], c, cd((l["x"], l["y"]))))
    ev.sort()
    sp = sorted((l["born"], cd((l["x"], l["y"]))) for l in ctx.life if l["team"] == E and l["kind"] == "spike" and l["born"] < 100)
    for e in ev[:3]: dd[e[3]] += 1
    print("%-10s %-8s first losses %s | enemy spikes(born,dcore) %s" % (g["opp"][:10], g["map"], ev[:4], sp[:5]))
print(sorted(dd.items()))
