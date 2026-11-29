"""v32 server games (ladder + scout tickets, from ops/results.jsonl our_version==32): rows incl. core-death anatomy.
python3 -I measure.py   (writes rows.jsonl).  Forbidden/sealed maps and held-out games are counted, never decoded."""
import json, os, sys
from collections import Counter
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-29-server-v31v32"))
import common  # noqa
import measure as M  # noqa
import cutlib as CL, graphfeat as G  # noqa
from concurrent.futures import ThreadPoolExecutor
cheb = CL.cheb


def games():
    ops = common.challenge.Ops()
    H = common.holdout.Holdout()
    out = []
    for l in open(os.path.join(common.ROOT, "ops", "results.jsonl")):
        r = json.loads(l)
        if r["our_version"] != 32:
            continue
        S = r["our_seat"]; E = "B" if S == "A" else "A"
        for g in r["games"]:
            gid = "%s_game_%s" % (r["match_id"], g["n"])
            hold = H.why(r["match_id"], g["map"], r["opponent"]["team_id"]) or H.why(r["match_id"], g["map"], common.OUR_ID)
            if g["map"] in common.FORBID: hold = hold or "forbidden"
            out.append({"gid": gid, "match_id": r["match_id"], "game": g["n"], "version": 32, "kind": r["kind"], "team": r["opponent"]["team_name"],
                        "team_id": r["opponent"]["team_id"], "map": g["map"], "seat": S, "opp_seat": E, "cond": g["win_condition"],
                        "d": 0.5 if g["winner_side"] is None else (1.0 if g["winner_side"] == S else 0.0), "holdout": hold,
                        "path": os.path.join(common.REPLAYS, gid + ".replay26")})
    return out, ops


def extra(g, row):
    S, E = g["seat"], g["opp_seat"]
    ctx = CL.Ctx(g["path"]); D = ctx.D; N = ctx.N
    rd = D["rounds"]
    row["ti_final"] = {"us": rd[-1][S]["titanium_collected"], "opp": rd[-1][E]["titanium_collected"]}
    row["end_r"] = N
    # connected Ti harvesters at r500
    c500 = {S: None, E: None}
    if N > 500:
        for st in G.iter_states(g["path"]):
            if st.r == 500:
                for T in (S, E):
                    gr = G.flow_graph(st, T); reach = G._reach_core(gr)
                    c500[T] = sum(1 for p, k in gr["nodes"].items() if k == "harvester" and st.env(*p) == G.ORE_TI and p in reach)
                break
    row["c500"], row["c500_opp"] = c500[S], c500[E]
    row["builders_alive_end"] = rd[-1][S].get("builder_bots") if isinstance(rd[-1][S], dict) else None
    # core anatomy
    core = ctx.core[S]
    cd = [e for e in D["events"] if e[1] == "damage" and e[4] == "core" and e[3] == S]
    row["core_dmg_events"] = len(cd)
    if cd:
        row["core_first_dmg_r"] = cd[0][0]; row["core_dmg_total"] = sum(e[7] for e in cd)
    kinds = Counter(); dist = []; builder_att = 0
    for e in D["events"]:
        if e[1] == "fire" and e[2] == E and (e[6], e[7]) in core:
            kinds[e[3]] += 1; dist.append(cheb((e[4], e[5]), (min(c[0] for c in core), min(c[1] for c in core))))
        elif e[1] == "attack" and e[3] == E and (e[6], e[7]) in core:
            builder_att += 1
    row["core_hits_by_kind"] = dict(kinds); row["core_hits_builder_attacks"] = builder_att
    row["core_hit_dist_median"] = sorted(dist)[len(dist) // 2] if dist else None
    # enemy turrets built (kind) and nearest to our core; ours near core
    et = [l for l in ctx.life if l["team"] == E and l["kind"] in ("gunner", "sentinel", "launcher", "breach", "spike", "turret")]
    row["opp_bldg_kinds"] = dict(Counter(l["kind"] for l in ctx.life if l["team"] == E and l["kind"] not in ("conveyor", "builder_bot", "core", "harvester", "junction", "bridge", "splitter", "sorter", "armored_conveyor")))
    row["our_bldg_kinds"] = dict(Counter(l["kind"] for l in ctx.life if l["team"] == S and l["kind"] not in ("conveyor", "builder_bot", "core", "harvester", "junction", "bridge", "splitter", "sorter", "armored_conveyor")))
    near = [l for l in ctx.life if l["team"] == E and l["kind"] in ("gunner", "sentinel", "launcher", "breach", "spike") and min(cheb((l["x"], l["y"]), q) for q in core) <= 12]
    row["opp_turrets_within12_of_our_core"] = len(near)
    row["opp_first_turret_near_r"] = min([l["born"] for l in near], default=None)
    # our turret fire in last 30 rounds + our builders alive in last round
    last = N - 1
    row["our_fires_last30"] = sum(1 for e in D["events"] if e[1] == "fire" and e[2] == S and e[0] >= last - 30)
    row["our_builders_alive_last"] = sum(1 for l in ctx.bots[S] if ctx.alive(l, last))
    row["opp_builders_alive_last"] = sum(1 for l in ctx.bots[E] if ctx.alive(l, last))
    row["our_builders_total"] = len(ctx.bots[S])
    row["our_first_turret_r"] = min([l["born"] for l in ctx.life if l["team"] == S and l["kind"] in ("gunner", "sentinel", "launcher", "breach")], default=None)
    return row


def one(g):
    try:
        row = M.measure(g)
        row.update({"kind": g["kind"], "map": g["map"], "cond": g["cond"]})
        return extra(g, row)
    except Exception:
        import traceback
        return {"gid": g["gid"], "error": traceback.format_exc()[-500:]}


if __name__ == "__main__":
    gs, ops = games()
    print("games", len(gs), "held/forbidden", sum(1 for g in gs if g["holdout"]), Counter(g["map"] for g in gs))
    use = [g for g in gs if not g["holdout"]]
    os.makedirs(common.REPLAYS, exist_ok=True)
    def dl(g):
        if os.path.isfile(g["path"]) and os.path.getsize(g["path"]) > 0: return 1
        ok, out = ops.fc.run(["match", "replay", g["match_id"], "--game", str(g["game"]), "--output", g["path"]])
        return int(ok and os.path.isfile(g["path"]))
    with ThreadPoolExecutor(4) as ex: res = list(ex.map(dl, use))
    print("downloaded ok", sum(res), "of", len(use), flush=True)
    use = [g for g, r in zip(use, res) if r]
    with Pool(4) as p, open(os.path.join(HERE, "rows.jsonl"), "w") as f:
        for r in p.imap_unordered(one, use):
            f.write(json.dumps(r) + "\n")
    json.dump([{k: g[k] for k in ("gid", "kind", "team", "map", "cond", "d", "holdout")} for g in gs], open(os.path.join(HERE, "all_games.json"), "w"))
