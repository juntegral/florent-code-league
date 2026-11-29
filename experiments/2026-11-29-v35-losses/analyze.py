"""v35 lost server games: facts per game. python3 -I analyze.py > losses.json  (reads ops/scoreboard_rows.jsonl; replays in scratch only)"""
import json, os, sys
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-29-server-v31v32"))
import common  # noqa
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-27-cut-count"))
import cutlib as CL  # noqa
cheb = CL.cheb
TUR = ("gunner", "sentinel", "launcher", "breach")
H = common.holdout.Holdout()
out = []
for l in open(os.path.join(common.ROOT, "ops", "scoreboard_rows.jsonl")):
    r = json.loads(l)
    if r.get("ver") != 35 or r["result"] != 0.0: continue
    if r["map"] in common.FORBID: continue
    if H.why(r["match_id"], r["map"], common.OUR_ID) : continue
    path = os.path.join(common.REPLAYS, r["gid"] + ".replay26")
    if not os.path.isfile(path): out.append({"gid": r["gid"], "missing": True}); continue
    S = r["seat"]; E = "B" if S == "A" else "A"
    ctx = CL.Ctx(path); D = ctx.D; N = ctx.N; rd = D["rounds"]
    core = ctx.core[S]
    ti = lambda T, k: rd[min(k, N - 1)][T]["titanium_collected"]
    d = {"gid": r["gid"], "opp": r["opp"], "map": r["map"], "rounds": N, "cond": r["cond"], "c150": r["c150"], "c150_opp": r["c150_opp"],
         "first_cut_r": r["first_cut_r"], "first_cut_cause": r["first_cut_cause"],
         "ti500": [ti(S, 500), ti(E, 500)] if N > 500 else None, "ti800": [ti(S, 800), ti(E, 800)] if N > 800 else None,
         "ti_end": [ti(S, N - 1), ti(E, N - 1)]}
    near = [x for x in ctx.life if x["team"] == E and x["kind"] in TUR and min(cheb((x["x"], x["y"]), q) for q in core) <= 12]
    d["opp_near_turrets"] = len(near); d["opp_near_kinds"] = dict(Counter(x["kind"] for x in near)); d["opp_near_first_r"] = min([x["born"] for x in near], default=None)
    d["core_first_dmg_r"] = r["first_core_damage_r"]
    ours = [x for x in ctx.life if x["team"] == S and x["kind"] in TUR + ("spike",) and min(cheb((x["x"], x["y"]), q) for q in core) <= 12]
    d["our_near_kinds"] = dict(Counter(x["kind"] for x in ours)); d["our_near_first_r"] = min([x["born"] for x in ours], default=None)
    t = [x for x in ctx.life if x["team"] == S and x["kind"] in TUR]
    d["our_turrets"] = dict(Counter(x["kind"] for x in t)); d["our_turret_first_r"] = min([x["born"] for x in t], default=None)
    d["our_fires"] = sum(1 for e in D["events"] if e[1] == "fire" and e[2] == S)
    d["opp_near_killed"] = sum(1 for x in near if x["died"] is not None and x["died"] < N - 1)
    d["builders_killed_cause"] = dict(Counter(__import__("measure").bot_cause(ctx, S, x["id"], x["died"])[0] for x in ctx.bots[S] if x["died"] is not None)) if False else r["our_builders_killed_all"]
    d["spikes_us"] = r["spikes"]
    out.append(d)
json.dump(out, sys.stdout, indent=0)
