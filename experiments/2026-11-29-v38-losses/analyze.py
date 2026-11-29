"""v38 server games (35): facts per game. python3 -I analyze.py > games.json  (reads ops/scoreboard_rows.jsonl; replays in scratch only; holdout filtered)"""
import json, os, sys
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-29-server-v31v32"))
import common  # noqa
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-27-cut-count"))
import cutlib as CL  # noqa
TUR = ("gunner", "sentinel", "launcher", "breach")
H = common.holdout.Holdout()
def d2(p, core): return min((p[0]-q[0])**2 + (p[1]-q[1])**2 for q in core)
out = []
for l in open(os.path.join(common.ROOT, "ops", "scoreboard_rows.jsonl")):
    r = json.loads(l)
    if r.get("ver") != 38: continue
    if r["map"] in common.FORBID: continue
    if H.why(r["match_id"], r["map"], common.OUR_ID): out.append({"gid": r["gid"], "holdout": True}); continue
    path = os.path.join(common.REPLAYS, r["gid"] + ".replay26")
    S = r["seat"]; E = "B" if S == "A" else "A"
    ctx = CL.Ctx(path); D = ctx.D; N = ctx.N; rd = D["rounds"]; core = ctx.core[S]
    g = lambda T, k, f: rd[min(k, N-1)][T][f]
    d = {"gid": r["gid"], "opp": r["opp"], "map": r["map"], "seat": S, "res": r["result"], "cond": r["cond"], "N": N,
         "c150": r["c150"], "c150_opp": r["c150_opp"], "first_cut_r": r["first_cut_r"], "cut": r["first_cut_cause"], "dmg_r": r["first_core_damage_r"]}
    for k in (100, 200, 500, 1000):
        d["ti%d" % k] = [g(S, k, "titanium_collected"), g(E, k, "titanium_collected")] if N > k else None
    d["ti_end"] = [g(S, N-1, "titanium_collected"), g(E, N-1, "titanium_collected")]
    fv = lambda T: next((x["r"] for x in rd if x[T]["voltium_collected"] > 0), None)
    d["volt_first"] = [fv(S), fv(E)]
    d["volt_end"] = [g(S, N-1, "voltium_collected"), g(E, N-1, "voltium_collected")]
    et = sorted([x for x in ctx.life if x["team"] == E and x["kind"] in TUR and d2((x["x"], x["y"]), core) <= 64], key=lambda x: x["born"])
    d["e_near"] = dict(Counter(x["kind"] for x in et)); d["e_near_first"] = et[0]["born"] if et else None
    d["e_near_first_kind"] = et[0]["kind"] if et else None
    d["e_near_by_r100"] = sum(1 for x in et if x["born"] <= 100)
    mine = [x for x in ctx.life if x["team"] == S and x["kind"] in TUR + ("spike",) and d2((x["x"], x["y"]), core) <= 64]
    d["our_near"] = dict(Counter(x["kind"] for x in mine)); d["our_near_first"] = min([x["born"] for x in mine], default=None)
    fr = d["e_near_first"]
    if fr is not None:
        d["at_first"] = {"ti": g(S, fr, "titanium"), "ammo": g(S, fr, "ammo"), "volt": g(S, fr, "voltium"), "units": g(S, fr, "units"),
                         "our_turrets_before": sum(1 for x in mine if x["kind"] in TUR and x["born"] <= fr),
                         "our_spikes_before": sum(1 for x in mine if x["kind"] == "spike" and x["born"] <= fr)}
        d["our_sent_after_first"] = [x["born"] for x in mine if x["kind"] == "sentinel" and x["born"] > fr][:5]
        d["our_gun_after_first"] = [x["born"] for x in mine if x["kind"] == "gunner" and x["born"] > fr][:5]
        d["e_near_killed"] = sum(1 for x in et if x["died"] is not None and x["died"] < N-1)
    d["our_turrets"] = dict(Counter(x["kind"] for x in ctx.life if x["team"] == S and x["kind"] in TUR))
    d["opp_turrets"] = dict(Counter(x["kind"] for x in ctx.life if x["team"] == E and x["kind"] in TUR))
    d["opp_spikes"] = sum(1 for x in ctx.life if x["team"] == E and x["kind"] == "spike")
    d["our_spikes"] = sum(1 for x in ctx.life if x["team"] == S and x["kind"] == "spike")
    d["core_hp_min"] = min(x[S]["core_hp"] for x in rd)
    d["core_dead_r"] = next((x["r"] for x in rd if x[S]["core_hp"] <= 0), None)
    d["bots_lost_by150"] = sum(1 for x in ctx.bots[S] if x["died"] is not None and x["died"] <= 150)
    d["opp_bots_lost_by150"] = sum(1 for x in ctx.bots[E] if x["died"] is not None and x["died"] <= 150)
    d["opp_harv"] = sum(1 for x in ctx.life if x["team"] == E and x["kind"] == "harvester" and x["born"] <= 150)
    d["our_harv"] = sum(1 for x in ctx.life if x["team"] == S and x["kind"] == "harvester" and x["born"] <= 150)
    out.append(d)
json.dump(out, sys.stdout, indent=0)
