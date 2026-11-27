"""Items 3, 4, 5 (the same-game counterfactual of C1 and C2: docs/selection-argument-12.md 7.2, 12.2, 12.3, 12.4, 12.7, 13.1, 13.3, 14.2) over the
70 server games of window v28 = PKG3. Input: runs/<gid>.json (run28.py: arm pkg3log vs noc1log / noc2log, both react from FROM) and the replays/stderr in
scratch WORK28/<gid>/. Per game and part:
  scene   the arm's first spike of the part (b, t) from its DL line, K = the opponent's chain buildings (harvester, conveyor, splitter) beside t at b - 1;
  hit facts  (i) a K building dies by b + 9 with cause spike, the earliest-placed live spike of ours beside it is t; (ii) the same kind on the same tile is
          alive at b + 9 in the counterfactual; the miss branches x1-x6, the unexplained ones; fidelity F1 (branch.fidelity of the real server game against the arm
          replay) and F2 (fid.f2 on the counterfactual replay with the 12.3 exemption and the 14.2 exemption, counted apart);
  cost    per raid (C1: every `raid spike` of the arm at b <= 150; C2: the `pass spike` lines at b <= 150 of the builder of the first one): gains (killed
          K buildings, interrupted flow rounds against the counterfactual), spent (the spike: DL ti0 - ti and the model; the scale term while the spike lives),
          delay from the counterfactual's `give ore=(x,y) w=n` lines (C1 only);
  harm    r150 connected Ti harvesters of ours, arm vs counterfactual, with the 12.7 / 13.1 mechanism filters.
Counts only, no verdict. Held-out games and forbidden maps refused before decoding. Writes cf28.json.
  FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-arg12-material/cf28.py > experiments/2026-11-27-arg12-material/cf28_log.txt"""
import collections, json, os, sys
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lib28 as L  # noqa: E402
ROOT = L.common.ROOT
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-26-arg11-count"))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-27-build-pkg3"))
import graphfeat as G  # noqa: E402
import spike_count as SC  # noqa: E402
import fid  # noqa: E402
import branch  # noqa: E402

SC.RMAX = 1000
cheb = SC.cheb
SHARE = {"conveyor": 1, "splitter": 1, "barrier": 1, "mine": 1, "harvester": 5, "launcher": 10, "spike": 10, "builder_bot": 20, "gunner": 20, "sentinel": 20}
BASE = {"conveyor": 3, "splitter": 6, "barrier": 3, "mine": 6, "harvester": 20, "launcher": 20, "spike": 20, "builder_bot": 30, "gunner": 20, "sentinel": 30}
CHAIN = ("harvester", "conveyor", "splitter")
PART = {"C1": "raid spike", "C2": "pass spike"}


def scale(g, team, r):
    return 100 + sum(SHARE.get(l["kind"], 0) for l in g.life if l["team"] == team and l["kind"] != "core" and g.alive(l, r))


def downstream(fg, p):
    seen, st = {p}, [p]
    while st:
        u = st.pop()
        for q in fg["edges"].get(u, ()):
            if q != G.CORE and q not in seen:
                seen.add(q)
                st.append(q)
    return seen


def ti_connected(g, team, r):
    """tiles of `team` Ti harvesters connected to the core in the state after round r."""
    fg = G.flow_graph(g.state(r), team)
    reach = G._reach_core(fg)
    return set(p for p, k in fg["nodes"].items() if k == "harvester" and p in reach and g.env(p) == G.ORE_TI)


def lifes(g, team, kind, xy):
    return [l for l in g.life if l["team"] == team and l["kind"] == kind and (l["x"], l["y"]) == xy]


def scene_facts(ga, gc, S, E, b, t, K, spike_life):
    """Hit facts of a scene on the arm replay ga and the counterfactual gc. S = our seat (placer), E = the opponent (victim)."""
    out = {"b": b, "t": list(t), "K": {str(i): [v[0], list(v[1])] for i, v in K.items()}}
    R = ga.R
    kinfo = {}
    for i, (kind, xy) in K.items():
        l = ga.byid[i]
        d = l["died"]
        row = {"kind": kind, "xy": list(xy), "died": d}
        if d is not None and d <= b + 9:
            row["cause"] = ga.cause(d, i, E, xy[0], xy[1])
            # attribution: the earliest-placed of our live spikes beside it at d
            near = [s for s in ga.life if s["team"] == S and s["kind"] == "spike" and ga.alive(s, d - 1 if d > 0 else d) and cheb((s["x"], s["y"]), xy) <= 1]
            near.sort(key=lambda s: (s["born"], s["id"]))
            row["first_spike"] = [near[0]["x"], near[0]["y"]] if near else None
            row["attr_t"] = bool(near and (near[0]["x"], near[0]["y"]) == t)
        # counterfactual: the same kind on the same tile alive at b + 9
        cf_alive = [c for c in lifes(gc, E, kind, xy) if gc.alive(c, min(b + 9, gc.R))]
        row["cf_alive_b9"] = bool(cf_alive)
        row["cf_exists_b1"] = any(gc.alive(c, b - 1) for c in lifes(gc, E, kind, xy))
        kinfo[i] = row
    out["kinfo"] = {str(i): v for i, v in kinfo.items()}
    killed = [i for i, v in kinfo.items() if v.get("cause") == "spike" and v.get("attr_t")]
    out["i"] = bool(killed)
    out["ii"] = any(kinfo[i]["cf_alive_b9"] for i in killed) if killed else None
    out["killed_by_t"] = [str(i) for i in killed]
    out["sp_died"] = spike_life["died"] if spike_life else None
    miss = {}
    if not killed:
        # branches
        died_any = [v for v in kinfo.values() if "cause" in v]
        if kinfo and len(died_any) == len(kinfo) and all(v["cause"] == "self_removed" for v in died_any):
            miss["x4"] = True
        elif any(v["cause"] in ("spike", "turret", "builder") for v in died_any):
            miss["x6"] = [dict(kind=v["kind"], cause=v["cause"], attr_t=v.get("attr_t")) for v in died_any if v["cause"] in ("spike", "turret", "builder")]
        else:
            heal = [h for r in range(b, min(R, b + 9) + 1) for (ht, hx, hy, hid) in ga.heals.get(r, []) if ht == E and any((hx, hy) == tuple(v["xy"]) for v in kinfo.values())]
            if heal:
                miss["x1"] = len(heal)
            if spike_life is not None and spike_life["died"] is not None and spike_life["died"] <= b + 9:
                miss["x2"] = spike_life["died"]
            body = [r for r in range(b + 1, min(R, b + 9) + 1) for v in kinfo.values() if ga.bot_at(tuple(v["xy"]), r) is not None and ga.bot_at(tuple(v["xy"]), r)["team"] == E]
            if body:
                miss["x3"] = len(body)
            if R < b + 9:
                miss["x5"] = R
            fired = [r for r in range(b + 1, min(R, b + 9) + 1) for (ft, fk, fx, fy, tx, ty) in ga.fires.get(r, []) if ft == S and fk == "spike" and (fx, fy) == t]
            out["spike_fired_b1_b9"] = len(fired)
            if not any(k in miss for k in ("x1", "x2", "x3", "x5")):
                miss["unexplained"] = "no_fire" if not fired else "other"
            if died_any:
                miss["other_deaths"] = [dict(kind=v["kind"], cause=v["cause"]) for v in died_any]
    out["miss"] = miss
    return out


def raid_cost(ga, gc, S, E, spikes, cf_gives, arm_gives, name_info, part):
    """spikes: [(b, (x, y), ti0, ti)] of the raid; returns the cost facts."""
    R = ga.R
    killed_ids, gain_b = set(), 0
    cut = {}
    spent_spike = spent_model = 0.0
    scale_term = 0.0
    rows = []
    for (b, t, ti0, ti, sp) in spikes:
        K = [l for l in ga.life if l["team"] == E and l["kind"] in CHAIN and ga.alive(l, b - 1) and cheb((l["x"], l["y"]), t) == 1]
        killed = [l for l in K if l["died"] is not None and b <= l["died"] <= b + 9 and ga.cause(l["died"], l["id"], E, l["x"], l["y"]) == "spike"]
        H = min(b + 40, R)
        for l in K:
            if l["died"] is not None and b <= l["died"]:
                for m in ga.life:
                    if m["team"] == E and m["kind"] == l["kind"] and (m["x"], m["y"]) == (l["x"], l["y"]) and m["born"] >= l["died"]:
                        H = min(H, m["born"])
        scV = scale(ga, E, b)
        gb = 0
        for l in killed:
            if l["id"] not in killed_ids:
                killed_ids.add(l["id"])
                gb += BASE[l["kind"]] * scV // 100
        gain_b += gb
        fg = G.flow_graph(ga.state(b - 1), E)
        reach = G._reach_core(fg)
        kt = set((l["x"], l["y"]) for l in K)
        hv = [p for p, kk in fg["nodes"].items() if kk == "harvester" and p in reach and ga.env(p) == G.ORE_TI and downstream(fg, p) & kt]
        ncut = 0
        for p in hv:
            la = [l for l in ga.life if l["team"] == E and l["kind"] == "harvester" and (l["x"], l["y"]) == p and ga.alive(l, b - 1)]
            for r in range(b, min(H, gc.R) + 1):
                arm_conn = bool(la) and any(ga.alive(l, r) for l in la) and p in ga.live_line(E, r)
                lc = [l for l in gc.life if l["team"] == E and l["kind"] == "harvester" and (l["x"], l["y"]) == p]
                cf_conn = any(gc.alive(l, r) for l in lc) and p in gc.live_line(E, r)
                if cf_conn and not arm_conn and (p, r) not in cut:
                    cut[(p, r)] = 1
                    ncut += 1
        scO = scale(ga, S, b)
        end = H if sp is None or sp["died"] is None else min(H, sp["died"])
        spend = sum(BASE.get(m["kind"], 0) * scale(ga, S, m["born"] - 1) // 100 for m in ga.life if m["team"] == S and m["kind"] in BASE and b < m["born"] <= end)
        st = 10.0 / scO * spend
        scale_term += st
        spent_spike += (ti0 - ti)
        spent_model += 20 * scO // 100
        rows.append({"b": b, "t": list(t), "K": len(K), "killed": len(killed), "gain_bld": gb, "cut_rounds": ncut, "H": H, "scale_term": round(st, 1),
                     "spike_cost_dl": ti0 - ti, "spike_cost_model": 20 * scO // 100, "spike_died": sp["died"] if sp else None})
    gain = gain_b + 2.5 * len(cut)
    D = {"lit": 0, "lit_cap": 0, "occ": 0, "occ_cap": 0}
    if part == "C1" and name_info is not None:
        r_name, n, r_end = name_info
        r_close = min(R, r_end, 190)
        seen = collections.Counter()
        for (a, ore, w) in cf_gives:
            if w != n or not (r_name <= a <= r_close):
                continue
            nx = [a2 for (a2, o2, w2) in arm_gives if o2 == ore and a2 >= a]
            a2 = min(nx) if nx else r_close + 1
            D["lit"] += max(0, a2 - a)
            D["lit_cap"] += max(0, min(a2, r_close + 1) - a)
            # occurrence reading: the k-th give of this ore in the counterfactual (all workers, all rounds up to the give) is matched to the k-th in the arm
            k = sum(1 for (a1, o1, w1) in cf_gives if o1 == ore and a1 <= a) - 1
            ag = sorted(a1 for (a1, o1, w1) in arm_gives if o1 == ore)
            a3 = ag[k] if 0 <= k < len(ag) else r_close + 1
            D["occ"] += max(0, a3 - a)
            D["occ_cap"] += max(0, min(a3, r_close + 1) - a)
    delay, delay_cap = D["lit"], D["lit_cap"]
    spent = spent_spike + scale_term + 2.5 * (delay or 0)
    spent_cap = spent_spike + scale_term + 2.5 * (delay_cap or 0)
    return {"spikes": rows, "gain_bld": gain_bld_round(gain_b), "cut_rounds": len(cut), "gain": round(gain, 1), "spike_cost": spent_spike, "spike_cost_model": spent_model,
            "scale_term": round(scale_term, 1), "delay": delay, "delay_cap": delay_cap, "delay_occ": D["occ"], "delay_occ_cap": D["occ_cap"], "spent": round(spent, 1), "spent_cap": round(spent_cap, 1),
            "spent_no_delay": round(spent_spike + scale_term, 1), "cost_miss_occ": spent_spike + scale_term + 2.5 * D["occ"] > gain, "cost_miss_occ_cap": spent_spike + scale_term + 2.5 * D["occ_cap"] > gain, "cost_miss": spent > gain, "cost_miss_cap": spent_cap > gain, "cost_miss_no_delay": spent_spike + scale_term > gain,
            "kinds": None}


def gain_bld_round(x):
    return x


def one(args):
    gid, part = args
    g = L.games()[gid]
    r = L.runs()[gid]
    G.refuse_holdout(g["path"], g["map"], g["team_id"])
    G.refuse_holdout(g["path"], g["map"], L.common.OUR_ID)
    assert g["map"] not in L.common.SEEN_FORBID
    pr = r["pairs"][part]
    res = {"gid": gid, "team": g["team"], "map": g["map"], "part": part, "react_from": pr.get("react_from"), "r_part": pr.get("r_part"),
           "r_div_arm": pr.get("r_div_arm"), "r_div_cf": pr.get("r_div_cf")}
    if pr.get("react_from") is None:
        return res
    w = L.wdir(gid)
    la, lb = os.path.join(w, pr["arm_react"] + ".replay26"), os.path.join(w, pr["cf_react"] + ".replay26")
    ea, eb = la[:-9] + ".err", lb[:-9] + ".err"
    S, E = g["seat"], g["opp_side"]
    ga, gc = SC.Game(la), SC.Game(lb)
    dla, dlb = L.dl(ea), L.dl(eb)
    part_lines = [(k, rr, who, u, xy, kv) for k, rr, who, u, xy, kv, rest in dla if k == PART[part]]
    res["n_lines"] = len(part_lines)
    # harm (12.7, 13.1), whether or not a scene exists
    rt = min(150, ga.R, gc.R)
    ta, tc = ti_connected(ga, S, rt), ti_connected(gc, S, rt)
    harm = {"r": rt, "arm_ti": len(ta), "cf_ti": len(tc), "less": len(ta) < len(tc)}
    if part == "C1":
        names = [(rr, int(kv["n"])) for k, rr, who, u, xy, kv, rest in dla if k == "raid name"]
        r_name, n = (names[0] if names else (None, None))
        cg = L.gives(eb)
        n1 = []
        if r_name is not None:
            for (a, ore, w_) in cg:
                if w_ == n and r_name <= a <= 150 and ore in tc and ore not in ta:
                    n1.append(list(ore))
        n2 = [rr for k, rr, who, u, xy, kv, rest in dlb if k == "turn" and kv.get("u") == str(n) and kv.get("br") in ("ld", "hold", "defend") and r_name is not None and r_name <= rr <= 150]
        harm.update({"name_round": r_name, "n": n, "n1_ore_lost": n1, "n2_turns": len(n2), "n2_rounds_head": n2[:5], "filter": bool(n1 or n2)})
        harm["harm"] = bool(harm["less"] and harm["filter"])
    else:
        fp = part_lines[0][1] if part_lines else None
        da = sum(1 for l in ga.life if l["team"] == S and l["kind"] == "builder_bot" and l["died"] is not None and (pr.get("r_part") or 0) <= l["died"] <= rt)
        dc = sum(1 for l in gc.life if l["team"] == S and l["kind"] == "builder_bot" and l["died"] is not None and (pr.get("r_part") or 0) <= l["died"] <= rt)
        harm.update({"first_pass_round": fp, "r_part": pr.get("r_part"), "first_div_is_pass": fp is not None and pr.get("r_part") in (fp, fp - 1), "deaths_arm": da, "deaths_cf": dc})
        harm["harm"] = bool(harm["less"] and harm["first_div_is_pass"] and da == dc)
    res["harm"] = harm
    if not part_lines:
        return res
    k0, b, who, u0, t, kv0 = part_lines[0]
    sc = fid.scene_check(la, ea, lb, os.path.join(w, "opp_react", "script.json"), E, part, server=g["path"])
    res["fid"] = {"f1": sc.get("f1"), "f2_ok": sc["f2"]["ok"], "n_counted": sc["f2"]["n_counted"], "n_exempt": sc["f2"]["n_exempt"], "n_exempt_unit": sc["f2"]["n_exempt_unit"],
                  "f2_counted": sc["f2"]["counted"][:6], "f2_ok_without_14_2": (sc["f2"]["n_counted"] + sc["f2"]["n_exempt_unit"]) == 0}
    K = {int(i): (v[0], tuple(v[1])) for i, v in sc["K"].items()}
    sl = [s for s in ga.life if s["team"] == S and s["kind"] == "spike" and (s["x"], s["y"]) == tuple(t) and s["born"] == b]
    res["scene"] = scene_facts(ga, gc, S, E, b, tuple(t), K, sl[0] if sl else None)
    res["scene"]["unit"] = u0
    res["scene"]["ti0_ti_hv"] = [kv0.get("ti0"), kv0.get("ti"), kv0.get("hv")]
    res["scene"]["kind"] = kv0.get("kind")
    # the raid's spikes
    if part == "C1":
        sel = [x for x in part_lines if x[1] <= 150]
    else:
        sel = [x for x in part_lines if x[1] <= 150 and x[3] == u0]
    spikes = []
    for k, rr, who_, u_, xy, kv in sel:
        spl = [s for s in ga.life if s["team"] == S and s["kind"] == "spike" and (s["x"], s["y"]) == xy and s["born"] == rr]
        spikes.append((rr, xy, int(kv["ti0"]), int(kv["ti"]), spl[0] if spl else None))
    name_info = None
    if part == "C1" and names:
        ends = [rr for k, rr, who_, u_, xy, kv, rest in dla if k == "raid end"]
        name_info = (names[0][0], names[0][1], min(ends) if ends else ga.R)
    if spikes:
        cost = raid_cost(ga, gc, S, E, spikes, L.gives(eb), L.gives(ea), name_info, part)
        cost["kinds"] = [kv.get("kind") for k, rr, who_, u_, xy, kv in sel]
        cost["n_spikes_150"] = len(spikes)
        res["cost"] = cost
    return res


def main():
    rs = L.runs()
    work = [(gid, part) for gid, r in sorted(rs.items()) if not r.get("refused") and not r.get("error") for part in ("C1", "C2")]
    print("$ FLORENT_SCRATCH=$F python3 -I experiments/2026-11-27-arg12-material/cf28.py (%d game-part pairs)" % len(work), flush=True)
    with Pool(3) as p:
        res = p.map(one, work)
    json.dump(res, open(os.path.join(HERE, "cf28.json"), "w"), indent=1, default=list)
    for x in res:
        sc = x.get("scene") or {}
        print(x["gid"][:8] + x["gid"][-2:], x["team"][:10], x["map"], x["part"], "from=%s r_part=%s" % (x["react_from"], x["r_part"]), "scene=", (sc.get("b"), sc.get("t")),
              "i=%s ii=%s miss=%s" % (sc.get("i"), sc.get("ii"), sc.get("miss")), "f1=%s f2=%s" % ((x.get("fid") or {}).get("f1", {}).get("ok"), (x.get("fid") or {}).get("f2_ok")),
              "harm=%s" % ((x.get("harm") or {}).get("harm")), flush=True)


if __name__ == "__main__":
    main()
