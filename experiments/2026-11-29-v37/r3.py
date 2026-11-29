import json, os, sys
sys.path.insert(0, "/home/user/florent-code-league/experiments/2026-11-29-server-v31v32")
import common
sys.path.insert(0, "/home/user/florent-code-league/experiments/2026-11-27-cut-count")
import cutlib as CL
H = common.holdout.Holdout()
L = json.load(open("/home/user/florent-code-league/experiments/2026-11-29-v35-losses/losses.json"))
rows = {json.loads(l)["gid"]: json.loads(l) for l in open(os.path.join(common.ROOT, "ops", "scoreboard_rows.jsonl"))}
want = [("The Flotte Experience","senja"),("The Flotte Experience","heimaey"),("Coreflood","fano"),("Coreflood","heimaey")]
for g in L:
    if (g["opp"], g["map"]) not in want: continue
    r = rows[g["gid"]]; assert r["map"] not in common.FORBID and not H.why(r["match_id"], r["map"], common.OUR_ID)
    ctx = CL.Ctx(os.path.join(common.REPLAYS, g["gid"] + ".replay26")); S = r["seat"]; E = CL.other(S); rd = ctx.D["rounds"]; core = ctx.core[S]
    cd = lambda l: min(CL.cheb((l["x"], l["y"]), q) for q in core)
    eb = sorted((l["born"], cd(l)) for l in ctx.life if l["team"] == E and l["kind"] == "builder_bot")
    # first round an enemy builder is within cheb 6 of our core: approximate from lifetimes? use states
    f = g["opp_near_first_r"]
    print(g["opp"][:10], g["map"], "enemy near turret r", f, "our turrets", sorted((l["born"], l["kind"], cd(l)) for l in ctx.life if l["team"] == S and l["kind"] in ("sentinel","gunner") and l["born"] < f + 40))
    print("   enemy near", sorted((l["born"], l["kind"], cd(l)) for l in ctx.life if l["team"] == E and l["kind"] in ("sentinel","gunner") and cd(l) <= 8)[:6])
    print("   stock ti/ammo", [(k, rd[k][S]["titanium"], rd[k][S]["ammo"], rd[k][S]["core_hp"]) for k in range(max(1, f - 15), min(len(rd), f + 25), 4)])
