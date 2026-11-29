"""Per game and our side: mechanism counts from a server replay (facts only). Definitions (README.md 방법).
Uses cutlib (experiments/2026-11-27-cut-count) for harvester cuts and causes, graphfeat flow graph for connected Ti harvesters.
  python3 -I measure.py OUT.jsonl [v20 v29 ...]   (rows of common.load(), not held out, replay present)"""
import json, os, sys
from collections import Counter
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common
sys.path.insert(0, os.path.join(common.ROOT, "experiments", "2026-11-27-cut-count"))
import cutlib as CL  # noqa: E402
import graphfeat as G  # noqa: E402
cheb = CL.cheb
BELTS = CL.BELTS
FORWARD = 6   # a spike of ours farther than this (Chebyshev) from our core block is "forward" (C1 raid)


def bot_cause(ctx, S, bid, dr):
    E = CL.other(S)
    pos = ctx.bpos[bid]
    l = ctx.byid[bid]
    ps = set()
    if pos:
        q = pos.get(dr - 1) or pos[max(pos)]
        ps.add(q)
    pe = None
    for (r, x, y) in l.get("path", []):
        if r <= dr:
            pe = (x, y)
    if pe:
        ps.add(pe)
    if not ps:
        return "unknown", None
    p = pe or next(iter(ps))
    mr = ctx.mine_v.get(bid)
    if mr is not None and dr - 1 <= mr <= dr:
        return "mine", p
    if bid in ctx.pit:
        return "pit", p
    if not any((rr, bid) in ctx.dmg for rr in (dr, dr - 1)):
        return "no_damage(pit/self)", p
    for rr in (dr, dr - 1):
        for (ft, fk, fx, fy, tx, ty) in ctx.fires.get(rr, []):
            if ft == E and fk == "spike" and any(cheb((fx, fy), q) <= 1 for q in ps):
                return "spike", p
    for rr in (dr, dr - 1):
        for (ft, fk, fx, fy, tx, ty) in ctx.fires.get(rr, []):
            if ft == E and fk in CL.TURRET_FIRE and (tx, ty) in ps:
                return "turret", p
    for rr in (dr, dr - 1):
        for (at, tx, ty, _) in ctx.attacks.get(rr, []):
            if at == E and (tx, ty) in ps:
                return "builder", p
    return "other", p


def measure(g):
    S, E = g["seat"], g["opp_seat"]
    path = g["path"]
    ctx = CL.Ctx(path)
    N = ctx.N
    row = {"gid": g["gid"], "version": g["version"], "opp": g["team"], "opp_id": g["team_id"], "map": g["map"], "seat": S,
           "result": g["d"], "cond": g["cond"], "rounds": N}
    # connected Ti harvesters at r150, both sides (lever)
    c150 = {S: None, E: None}
    for st in G.iter_states(path):
        if st.r == 150:
            for T in (S, E):
                gr = G.flow_graph(st, T)
                reach = G._reach_core(gr)
                c150[T] = sum(1 for p, k in gr["nodes"].items() if k == "harvester" and st.env(*p) == G.ORE_TI and p in reach)
            break
    row["c150"], row["c150_opp"] = c150[S], c150[E]
    # harvesters: cuts and deaths
    an = CL.analyze(path, S)
    cuts = []
    hdeath = Counter()
    for h in an["harv"]:
        for cu in h["cuts"]:
            cuts.append((cu["r"], cu.get("cause"), h["id"]))
        if h["died"] is not None and h["died"] <= 150:
            hdeath[h.get("death_cause", "?")] += 1
    cuts.sort()
    row["first_cut_r"], row["first_cut_cause"] = (cuts[0][0], cuts[0][1]) if cuts and cuts[0][0] <= 150 else (None, None)
    row["ncuts150"] = sum(1 for c in cuts if c[0] <= 150)
    row["cut_causes150"] = dict(Counter(c[1] for c in cuts if c[0] <= 150))
    row["harv_killed150"] = dict(hdeath)
    row["ti_harv_built150"] = sum(1 for h in an["harv"] if h["born"] <= 150)
    # our builders killed by cause <=150; thrown
    bk, bk_all = Counter(), Counter()
    thrown = {"ours": 0, "ours150": 0, "opp": 0}
    thrown_mine_dead = 0
    thrown_mine_dead150 = 0
    ours_mine_own = 0
    mine_owner = {l["id"]: l["team"] for l in ctx.life if l["kind"] == "mine"}
    for l in ctx.bots[S]:
        pos = ctx.bpos[l["id"]]
        rs = sorted(pos)
        for a, b in zip(rs, rs[1:]):
            if b == a + 1 and abs(pos[a][0] - pos[b][0]) + abs(pos[a][1] - pos[b][1]) > 1:
                thrown["ours"] += 1
                thrown["ours150"] += b <= 150
        if l["died"] is not None:
            c, p = bot_cause(ctx, S, l["id"], l["died"])
            bk_all[c] += 1
            if l["died"] <= 150:
                bk[c] += 1
    # mines: ours placed, enemy builders killed, own builders killed by our mines, throws onto mines
    mines_me = [l for l in ctx.life if l["kind"] == "mine" and l["team"] == S]
    row["mines"] = len(mines_me)
    row["mines150"] = sum(1 for l in mines_me if l["born"] <= 150)
    ek = 0
    ek_mines = set()
    for e in ctx.D["events"]:
        if e[1] != "mine":
            continue
        r, mid, vid = e[0], e[2], e[3]
        v = ctx.byid.get(vid)
        if v is None or v["kind"] != "builder_bot":
            continue
        if mine_owner.get(mid) == S and v["team"] == E and v["died"] is not None and v["died"] <= r + 1:
            ek += 1; ek_mines.add(mid)
        if mine_owner.get(mid) == S and v["team"] == S:
            ours_mine_own += 1
        if mine_owner.get(mid) == E and v["team"] == S and v["died"] is not None and v["died"] <= r + 1:
            pos = ctx.bpos[vid]
            prev = pos.get(r - 1)
            if prev is not None and abs(prev[0] - e[4]) + abs(prev[1] - e[5]) > 1:
                thrown_mine_dead += 1
                thrown_mine_dead150 += r <= 150
    # opp builders thrown by us
    for l in ctx.bots[E]:
        pos = ctx.bpos[l["id"]]
        rs = sorted(pos)
        for a, b in zip(rs, rs[1:]):
            if b == a + 1 and abs(pos[a][0] - pos[b][0]) + abs(pos[a][1] - pos[b][1]) > 1:
                thrown["opp"] += 1
    row["our_builders_killed150"] = dict(bk)
    row["our_builders_killed_all"] = dict(bk_all)
    row["our_builders_thrown"] = thrown["ours"] + thrown_mine_dead; row["our_builders_thrown150"] = thrown["ours150"] + thrown_mine_dead150
    row["opp_builders_thrown"] = thrown["opp"]
    row["K1_enemy_builders_killed"] = ek
    row["K1_mines_that_killed"] = len(ek_mines)
    row["mine_deaths_own_by_own_mines"] = ours_mine_own
    row["C3_thrown_onto_mines_dead"] = thrown_mine_dead
    # K2 relinks (proxy): our belt placed on a tile where our belt died to an enemy/mine cause (not self_removed) earlier
    lost = {}
    relinks = relinks150 = 0
    belts = sorted([l for l in ctx.life if l["team"] == S and l["kind"] in BELTS], key=lambda l: l["born"])
    ev = []
    for l in belts:
        ev.append((l["born"], 1, l))
        if l["died"] is not None:
            ev.append((l["died"], 0, l))
    ev.sort(key=lambda x: (x[0], x[1]))
    for r, typ, l in ev:
        t = (l["x"], l["y"])
        if typ == 0:
            c = ctx.cause(r, l["id"], S, t[0], t[1])
            if c != "self_removed":
                lost[t] = r
        else:
            if t in lost and r > lost[t]:
                relinks += 1; relinks150 += r <= 150
                del lost[t]
    row["K2_relinks_proxy"] = relinks; row["K2_relinks150_proxy"] = relinks150
    row["our_belts_lost_enemy"] = sum(1 for l in belts if l["died"] is not None and ctx.cause(l["died"], l["id"], S, l["x"], l["y"]) not in ("self_removed",))
    # C1 raid spikes: our spikes farther than FORWARD from our core block
    fw = [l for l in ctx.spikes[S] if min(cheb((l["x"], l["y"]), q) for q in ctx.core[S]) > FORWARD]
    row["spikes"] = len(ctx.spikes[S]); row["raid_spikes"] = len(fw)
    row["raid_spikes150"] = sum(1 for l in fw if l["born"] <= 150)
    killed = set()
    for l in ctx.life:
        if l["team"] != E or l["kind"] in ("builder_bot", "core") or l["died"] is None:
            continue
        r = l["died"]
        if ctx.cause(r, l["id"], E, l["x"], l["y"]) != "spike":
            continue
        for s in fw:
            if s["born"] <= r <= s["born"] + 9 and cheb((s["x"], s["y"]), (l["x"], l["y"])) <= 1:
                killed.add(l["id"]); break
    row["raid_bldg_killed_b9"] = len(killed)
    # builder that placed each forward spike died within 3 rounds (raider dying at once)
    quick = 0
    for s in fw:
        for (bid, tm, bx, by) in ctx.build_at.get((s["born"], s["x"], s["y"]), []):
            if tm == S:
                b = ctx.byid.get(bid)
                if b and b["died"] is not None and b["died"] <= s["born"] + 3:
                    quick += 1
                break
    row["raider_died_le3_after_spike"] = quick
    row["raid_spikes_died_le3"] = sum(1 for s in fw if s["died"] is not None and s["died"] <= s["born"] + 3)
    row["our_launchers"] = sum(1 for l in ctx.life if l["team"] == S and l["kind"] == "launcher")
    row["opp_launchers"] = sum(1 for l in ctx.life if l["team"] == E and l["kind"] == "launcher")
    row["tle"] = ctx.D["result"]["tle_turns"][S]
    return row


def safe(g):
    try:
        return measure(g)
    except Exception as e:  # noqa
        import traceback
        return {"gid": g["gid"], "error": traceback.format_exc()[-400:]}


if __name__ == "__main__":
    out = sys.argv[1]
    vs = [int(a[1:]) for a in sys.argv[2:]] or list(common.ARMS)
    gs, _ = common.load()
    gs = [g for g in gs if g["version"] in vs and not g["holdout"] and os.path.isfile(g["path"])]
    done = set()
    if os.path.isfile(out):
        done = {json.loads(l)["gid"] for l in open(out)}
    gs = [g for g in gs if g["gid"] not in done]
    print("to do", len(gs), flush=True)
    with Pool(4) as p, open(out, "a") as f:
        for i, r in enumerate(p.imap_unordered(safe, gs)):
            f.write(json.dumps(r) + "\n"); f.flush()
            if i % 20 == 0: print(i, flush=True)
