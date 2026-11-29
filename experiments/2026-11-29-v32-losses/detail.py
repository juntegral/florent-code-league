"""Extra facts for lost games (rows.jsonl result==0, not held out): core-death anatomy, raider fate, defence response.  python3 -I detail.py"""
import json, os, sys
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-29-server-v31v32"))
import common  # noqa
import measure as M  # noqa
import cutlib as CL  # noqa
cheb = CL.cheb
TUR = ("gunner", "sentinel", "launcher", "breach")
out = []
for l in open(os.path.join(HERE, "rows.jsonl")):
    r = json.loads(l)
    if r.get("result") != 0.0: continue
    path = os.path.join(common.REPLAYS, r["gid"] + ".replay26")
    S = r["seat"]; E = "B" if S == "A" else "A"
    ctx = CL.Ctx(path); D = ctx.D; N = ctx.N
    d = {"gid": r["gid"], "opp": r["opp"], "map": r["map"], "cond": r["cond"], "rounds": N}
    core = ctx.core[S]; cmin = (min(c[0] for c in core), min(c[1] for c in core))
    # enemy turrets that hit our core: shooter position distance, turret life
    shooters = {}
    for e in D["events"]:
        if e[1] == "fire" and e[2] == E and (e[6], e[7]) in core:
            shooters.setdefault((e[4], e[5]), Counter())[e[3]] += 1
    d["core_shooters"] = len(shooters)
    d["core_shooter_dist"] = sorted(cheb(p, cmin) for p in shooters)
    # life of enemy turrets within 12 of core
    et = [x for x in ctx.life if x["team"] == E and x["kind"] in TUR and min(cheb((x["x"], x["y"]), q) for q in core) <= 12]
    d["opp_t12"] = len(et); d["opp_t12_killed"] = sum(1 for x in et if x["died"] is not None and x["died"] < N - 1)
    d["opp_t12_killed_cause"] = dict(Counter(ctx.cause(x["died"], x["id"], E, x["x"], x["y"]) for x in et if x["died"] is not None and x["died"] < N - 1))
    d["opp_t12_born"] = sorted(x["born"] for x in et)[:12]
    ot = [x for x in ctx.life if x["team"] == S and x["kind"] in TUR]
    d["our_turrets"] = dict(Counter(x["kind"] for x in ot)); d["our_turret_born"] = sorted(x["born"] for x in ot)[:10]
    d["our_turrets_lost"] = sum(1 for x in ot if x["died"] is not None and x["died"] < N - 1)
    d["our_fires_total"] = sum(1 for e in D["events"] if e[1] == "fire" and e[2] == S)
    # core hp timeline: first dmg, last 
    hp = [(e[0], e[8]) for e in D["events"] if e[1] == "damage" and e[4] == "core" and e[3] == S]
    d["core_hp_end"] = hp[-1][1] if hp else None; d["core_dmg_first"] = hp[0][0] if hp else None
    # raider: builders that built forward spikes
    fw = [s for s in ctx.spikes[S] if min(cheb((s["x"], s["y"]), q) for q in core) > M.FORWARD]
    rd = {}
    for s in fw:
        for (bid, tm, bx, by) in ctx.build_at.get((s["born"], s["x"], s["y"]), []):
            if tm == S: rd.setdefault(bid, []).append(s["born"])
    d["raiders"] = []
    for bid, bs in rd.items():
        b = ctx.byid[bid]
        c = M.bot_cause(ctx, S, bid, b["died"])[0] if b["died"] is not None else "alive"
        d["raiders"].append({"born": b["born"], "spikes": len(bs), "first_spike": min(bs), "died": b["died"], "cause": c})
    d["fw_spikes_killed_enemy_bldg"] = r["raid_bldg_killed_b9"]
    d["builders_killed_cause_rounds"] = dict(Counter(M.bot_cause(ctx, S, x["id"], x["died"])[0] for x in ctx.bots[S] if x["died"] is not None))
    d["builder_death_rounds"] = sorted(x["died"] for x in ctx.bots[S] if x["died"] is not None)[:12]
    out.append(d)
json.dump(out, open(os.path.join(HERE, "loss_detail.json"), "w"), indent=0)
for d in out:
    print(d["opp"][:9], d["map"][:4], d["cond"][:4], d["rounds"], "shooters", d["core_shooters"], d["core_shooter_dist"][:6], "t12", d["opp_t12"], "killed", d["opp_t12_killed"], d["opp_t12_killed_cause"], "ourT", d["our_turrets"], d["our_turret_born"][:3], "lost", d["our_turrets_lost"], "fires", d["our_fires_total"], "raid", [(x["first_spike"], x["spikes"], x["died"], x["cause"]) for x in d["raiders"]][:3], "bdeath", d["builder_death_rounds"][:6])
