"""P5 facts on the 35 server games of window v26 (docs/selection-argument-10.md 16 + 17; 17 wins over 16; no verdict). Machine work.
Counted run = pkg1log record run (identical to the server game when run26's identity is null); counterfactual = nop5log (P1 only: P5 off) react game
from min(r_div) - 1 (run26.py: both arms play the react puppet from there). Two views as relay26.py: server (arm = server game) and samepuppet (arm = the
pkg1log react game of the pair); the harm cell is read in the server view (the cannot-tell rule compares the counterfactual's opponent with the server game's).
Per game:
  skips     `DL commit claim ghost skip` lines, episodes = runs of consecutive rounds of the same (ore, worker); games, opponents
  misfires  (ga) a skip whose (ore, worker) has no core mark line before it, or whose mark's unit has no builder-side `DL task_drop finish_done|finish_blocked` for
            that ore at or before the mark round ("unconfirmed": only the task_drop line is missing, a scripted finish has none);
            (na) `ghost skip-detail` with others > 0 and to=none; (da) the unit id at the skip differs from the unit id of the latest mark of (ore, worker)
            or the worker was born after that mark
  trial     the game's FIRST skip: round s, ore e1, excluded worker w1 (ties: first line), window [s, s+40]
            freed-worker path: w1 given another ore e2 in [s, s+40] (V3CLOG give, r_g); arm hit facts: e2's H not connected at r_g-1, connected at some r_c <= s+40 and
              r_c..r_c+4 (truth); counterfactual: w1 still ghost-held (the P5-off core gave e1 to w1 and gave w1 no other ore in the window); swap (17.3): the
              counterfactual connected the same e2 H within the window (any worker)
            ore path: another worker w2 given e1 in [s, s+40]; arm H(e1) connected at r_c+4 (r_c = first connection in the window, kept r_c..r_c+4);
              counterfactual: same H alive but not connected at r_c+4; swap: the counterfactual connected the same H within the window
            end branches (17.5) of w2's / w1's task on that ore: claim_only, direct (finish_done:delivered, nothing placed), plan_far, placed_not_connected
              (this task placed the harvester or a belt, the truth has H alive and cut r_drop+4), other:<why>, open (no end within the window)
            harm cell (17.4): w2 closed e1 within the window as claim_only / direct / plan_far / placed_not_connected and the counterfactual connected the same H in
              [s, s+190]; "cannot tell" when the counterfactual's opponent actions differ from the server game's opponent actions in [s, s+190] (first round, facts)
            cost: Ti (base costs 3 conveyor, 6 splitter, 20 harvester of the builds of that worker's unit in the task; the cost scale is NOT applied) and the
              task's rounds x 2.5, against the delivered rounds x 2.5 (connected rounds from r_c to the horizon = min(counterfactual connects, H death, r_div+40, game end))
  python3 -I experiments/2026-11-26-arg10-material/p5_26.py > p5_26.md   (also p5_26.json)"""
import collections, glob, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common26 as common  # noqa: E402
import relay10 as R  # noqa: E402
import branch  # noqa: E402

WORK = common.WORK26
STAY, HOR, DELIV = 4, 40, 2.5
WIN, HARM_WIN = 40, 190
BASE = {"conveyor": 3, "splitter": 6, "harvester": 20}
R_SKIP = re.compile(r"^DL commit claim ghost skip ore=\((\d+),(\d+)\) w=(\d+) r=(\d+)")
R_MARK = re.compile(r"^V3CLOG r=(\d+) ghost mark ore=\((\d+),(\d+)\) w=(\d+) typ=(\d+) id=(\S+)")
R_DET = re.compile(r"^V3CLOG r=(\d+) ghost skip-detail ore=\((\d+),(\d+)\) w=(\d+) mr=(\d+) born=(\d+) id=(\S+) others=(\d+) to=(\S+)")
R_GIVE = re.compile(r"^V3CLOG r=(\d+) give ore=\((\d+),(\d+)\) w=(\d+)")
R_DROP = re.compile(r"^DL task_drop (\S+) r(\d+) b(\S+)@(\d+) u(-?\d+) (\d+),(\d+) st=\S+ h=(\d) conn=(\S) placed=(\d)")


def parse(path):
    d = {"skip": [], "mark": [], "det": [], "give": [], "drop": []}
    for l in open(path).read().splitlines():
        for k, rx in (("skip", R_SKIP), ("mark", R_MARK), ("det", R_DET), ("give", R_GIVE), ("drop", R_DROP)):
            m = rx.match(l)
            if m:
                d[k].append(m.groups())
                break
    out = {"skip": [(int(r), (int(x), int(y)), int(w)) for x, y, w, r in d["skip"]],
           "mark": [(int(r), (int(x), int(y)), int(w), int(t), i) for r, x, y, w, t, i in d["mark"]],
           "det": {(int(r), (int(x), int(y)), int(w)): {"mr": int(mr), "born": int(b), "id": i, "others": int(o), "to": to} for r, x, y, w, mr, b, i, o, to in d["det"]},
           "give": [(int(r), (int(x), int(y)), int(w)) for r, x, y, w in d["give"]],
           "drop": [{"why": w, "r": int(r), "num": n, "birth": int(b), "uid": int(u), "ore": (int(x), int(y)), "h": int(h), "conn": c, "placed": int(p)}
                    for w, r, n, b, u, x, y, h, c, p in d["drop"]]}
    return out


def unit_of(P, w, r):
    """unit id of worker number w at round r (latest task_drop line or mark of w at or before r + the lines right after), else None."""
    ev = [(x["r"], x["uid"]) for x in P["drop"] if x["num"] == str(w)] + [(m[0], int(m[4])) for m in P["mark"] if m[2] == w and m[4].lstrip("-").isdigit()]
    ev.sort()
    before = [u for q, u in ev if q <= r]
    return before[-1] if before else (ev[0][1] if ev else None)


def task_end(P, w, ore, r_from, r_to):
    """first task_drop of worker number w on ore in [r_from, r_to]."""
    for x in P["drop"]:
        if x["num"] == str(w) and x["ore"] == ore and r_from <= x["r"] <= r_to:
            return x
    return None


def end_branch(T, x, ore):
    if x is None:
        return "open"
    why = x["why"]
    if why == "finish_done:claim_only":
        return "claim_only"
    if why == "finish_blocked:plan_far":
        return "plan_far"
    if why == "finish_done:delivered" and not x["placed"]:
        return "direct"
    q = min(x["r"] + 4, T.last)
    if x["placed"] and T.alive(q, ore) and not T.conn(q, ore):
        return "placed_not_connected"
    if why == "finish_done:delivered":
        return "delivered_placed"
    return "other:" + why


def builds_cost(T, uid, lo, hi):
    """base Ti and count of the builds by unit uid in rounds lo..hi (scene events: builder_build target joined with the entity placed on that tile that round)."""
    n, ti = 0, 0
    if uid is None:
        return {"n": None, "base_ti": None}
    for q in range(max(lo, 0), min(hi, T.last) + 1):
        ev = T.G.ev[q]
        pl = {(x, y): k for i, k, x, y, t in ev["placed"]}
        for bid, x, y in ev["builds"]:
            if bid == uid and (x, y) in pl and pl[(x, y)] in BASE:
                n += 1; ti += BASE[pl[(x, y)]]
    return {"n": n, "base_ti": ti}


def conn_stay(T, ore, lo, hi, fresh_at=None):
    """first r_c in [lo, hi] with H(ore) alive and connected and held r_c..r_c+4 (truth); fresh_at: require not connected at that round."""
    if fresh_at is not None and T.conn(fresh_at, ore):
        return None, "conn_before"
    for q in range(lo, min(hi, T.last) + 1):
        if T.conn(q, ore) and T.alive(q, ore):
            if q + STAY <= T.last and all(T.conn(z, ore) for z in range(q, q + STAY + 1)):
                return q, "stays"
            return None, "connected_not_staying(r%d)" % q
    return None, "no_connection"


def conn_any(C, ore, lo, hi):
    return next((q for q in range(lo, min(hi, C.last) + 1) if C.conn(q, ore) and C.alive(q, ore)), None)


def opp_div(srv_path, cf_path, opp_side, lo, hi):
    """first round in lo..hi where the opponent's recorded actions of the counterfactual game differ from the server game's (all units, per round, ids ignored)."""
    a = branch.build_script(srv_path, check_holdout=False)["teams"][opp_side]
    b = branch.build_script(cf_path, check_holdout=False)["teams"][opp_side]
    for r in range(lo, hi + 1):
        x = sorted(json.dumps(v, sort_keys=True) for v in (a.get(str(r), {}) or {}).values())
        y = sorted(json.dumps(v, sort_keys=True) for v in (b.get(str(r), {}) or {}).values())
        if x != y:
            return r
    return None


def counts(g, P):
    """(ga) (na) (da) per skip line."""
    fin = {}
    for x in P["drop"]:
        if x["why"].startswith(("finish_done", "finish_blocked")):
            fin.setdefault((x["uid"], x["ore"]), x["r"])
    marks = collections.defaultdict(list)
    for r, ore, w, typ, idv in P["mark"]:
        marks[(ore, w)].append((r, idv))
    c = collections.Counter()
    rows = []
    for r, ore, w in P["skip"]:
        dt = P["det"].get((r, ore, w))
        ms = [m for m in marks.get((ore, w), []) if m[0] <= r]
        ga = "ok"
        if not ms or dt is None:
            ga = "MISFIRE(no mark)"
        else:
            mr, idv = ms[-1]
            u = int(idv) if idv.lstrip("-").isdigit() else None
            f0 = fin.get((u, ore))
            ga = "unconfirmed" if f0 is None else ("MISFIRE(finish after mark)" if f0 > mr else "ok")
        na = dt is not None and dt["others"] > 0 and dt["to"] == "none"
        da = bool(dt is not None and ms and (dt["id"] != ms[-1][1] or dt["born"] > ms[-1][0]))
        c["skip"] += 1; c["ga"] += ga.startswith("MISFIRE"); c["ga_unconf"] += ga == "unconfirmed"; c["na"] += bool(na); c["da"] += da
        rows.append({"r": r, "ore": ore, "w": w, "ga": ga, "na": bool(na), "da": da, "detail": dt})
    ep, prev = 0, {}
    for r, ore, w in sorted(P["skip"]):
        if prev.get((ore, w)) is None or r > prev[(ore, w)] + 1:
            ep += 1
        prev[(ore, w)] = r
    c["ep"] = ep
    return c, rows


def trial(g, T, P, C, Pc, r_cf_div, srv_path, cf_path, with_harm):
    """first-skip trial facts (see the module doc)."""
    if not P["skip"]:
        return None
    s, e1, w1 = min(P["skip"], key=lambda x: x[0])
    ties = [list(x) for x in P["skip"] if x[0] == s]
    res = {"s": s, "e1": list(e1), "w1": w1, "ties_same_round": ties, "window": [s, s + WIN], "cf_same_game": C is T}
    dt = P["det"].get((s, e1, w1))
    res["skip_detail"] = dt
    last = T.last
    # ---------- freed-worker path
    fr = {}
    gv = [x for x in P["give"] if x[2] == w1 and x[1] != e1 and s <= x[0] <= s + WIN]
    if gv:
        r_g, e2, _ = min(gv, key=lambda x: x[0])
        fr.update({"gave_other_ore": True, "r_g": r_g, "e2": list(e2)})
        rc, why = conn_stay(T, e2, r_g, s + WIN, fresh_at=r_g - 1)
        fr["arm_conn"] = {"r_c": rc, "fact": why, "alive_at_rg1": T.alive(r_g - 1, e2)}
        rc_any, why_any = conn_stay(T, e2, r_g, s + WIN, None)
        fr["arm_conn_even_if_before"] = {"r_c": rc_any, "fact": why_any}
        uid = unit_of(P, w1, r_g)
        x = task_end(P, w1, e2, r_g, s + WIN + 40)
        fr["w1_unit"] = uid
        fr["task_end"] = {"why": x["why"], "r": x["r"], "placed": x["placed"], "h": x["h"]} if x else None
        fr["end_branch"] = end_branch(T, x, e2)
        end_r = x["r"] if x else min(s + WIN, last)
        fr["cost"] = dict(builds_cost(T, uid, r_g, end_r), task_rounds=end_r - r_g + (1 if x else 0), delay_ti=(end_r - r_g + 1) * DELIV)
        # truth near the task: new enemy spike next to e2 / H death in the window
        fr["h_dead_in_window"] = (not T.alive(min(s + WIN, last), e2)) if T.alive(r_g - 1, e2) else None
        fr["new_enemy_spike_near_e2"] = [[q, list(p)] for q, p in T.new_spikes_near({tuple(e2)}, tuple(e2), r_g, s + WIN)][:4]
        # counterfactual: w1 still ghost-held
        cfg = [x_ for x_ in Pc["give"] if x_[2] == w1 and s - 1 <= x_[0] <= s + WIN]
        cfe1 = [x_[0] for x_ in cfg if x_[1] == e1]
        cfo = [list(x_) for x_ in cfg if x_[1] != e1]
        fr["cf"] = {"gave_e1_to_w1_at": cfe1[:1], "w1_other_gives_in_window": cfo[:4]}
        fr["cf_w1_ghost_held"] = bool(cfe1) and not cfo
        fr["cf_conn_e2_in_window"] = conn_any(C, e2, s, s + WIN) if (C is not T and not C.conn(s - 1, e2)) else (None if C is T else "already_connected_before_s")
        fr["cf_e2_alive_cut_at_rc4"] = (C.alive(rc + STAY, e2) and not C.conn(rc + STAY, e2) and rc + STAY <= C.last) if (rc is not None and C is not T) else None
        arm_hit = rc is not None
        fr["local_hit"] = bool(arm_hit and fr["cf_w1_ghost_held"] and fr["cf_conn_e2_in_window"] is None)
        fr["swap"] = bool(arm_hit and fr["cf_conn_e2_in_window"] not in (None, "already_connected_before_s"))
        fr["swap_conn_round"] = fr["cf_conn_e2_in_window"] if fr["swap"] else None
    else:
        fr.update({"gave_other_ore": False, "local_hit": False, "swap": False})
        # what w1 was doing instead, facts: any task of w1 in the window
        fr["w1_tasks_in_window"] = [{"why": x["why"], "r": x["r"], "ore": list(x["ore"])} for x in P["drop"] if x["num"] == str(w1) and s <= x["r"] <= s + WIN][:4]
        fr["free_workers_at_skip"] = dt["others"] if dt else None
    res["freed"] = fr
    # ---------- ore path
    op = {}
    g2 = [x for x in P["give"] if x[1] == e1 and x[2] != w1 and s <= x[0] <= s + WIN]
    if g2:
        r_g, _, w2 = min(g2, key=lambda x: x[0])
        op.update({"given_to_other": True, "r_g": r_g, "w2": w2})
        rc, why = conn_stay(T, e1, s, s + WIN, fresh_at=s - 1)
        op["arm_conn"] = {"r_c": rc, "fact": why, "alive_at_s1": T.alive(s - 1, e1), "conn_at_s1": T.conn(s - 1, e1)}
        uid = unit_of(P, w2, r_g)
        x = task_end(P, w2, e1, r_g, s + WIN)
        x_late = x or task_end(P, w2, e1, r_g, last)
        op["w2_unit"] = uid
        op["task_end"] = {"why": x["why"], "r": x["r"], "placed": x["placed"], "h": x["h"]} if x else None
        op["task_end_after_window"] = {"why": x_late["why"], "r": x_late["r"]} if (x is None and x_late) else None
        op["end_branch"] = end_branch(T, x, e1)
        end_r = x["r"] if x else min(s + WIN, last)
        op["cost"] = dict(builds_cost(T, uid, r_g, end_r), task_rounds=end_r - r_g + (1 if x else 0), delay_ti=(end_r - r_g + 1) * DELIV)
        op["cf_conn_in_window"] = conn_any(C, e1, s, s + WIN) if C is not T else None
        op["cf_alive_cut_at_rc4"] = (C.alive(rc + STAY, e1) and not C.conn(rc + STAY, e1) and rc + STAY <= C.last) if (rc is not None and C is not T) else None
        op["local_hit"] = bool(rc is not None and op["cf_alive_cut_at_rc4"] and op["cf_conn_in_window"] is None)
        op["swap"] = bool(rc is not None and op["cf_conn_in_window"] is not None)
        op["swap_conn_round"] = op["cf_conn_in_window"] if op["swap"] else None
        # harm cell 17.4
        if with_harm:
            closed = op["end_branch"] in ("claim_only", "direct", "plan_far", "placed_not_connected")
            cf190 = conn_any(C, e1, s, s + HARM_WIN) if C is not T else None
            od = opp_div(srv_path, cf_path, g["opp_side"], s, min(s + HARM_WIN, last, C.last)) if C is not T else None
            op["harm"] = {"w2_closed_in_40": closed, "closed_as": op["end_branch"] if closed else None, "cf_connected_in_190": cf190,
                          "cf_opponent_actions_first_diff_in_[s,s+190]": od, "opp_diff_not_after_cf_connection": bool(od is not None and cf190 is not None and od <= cf190), "harm_candidate": bool(closed and cf190 is not None),
                          "cannot_tell": bool(closed and cf190 is not None and od is not None)}
        # reasons (facts) for a miss
        op["h_dead_in_window"] = (not T.alive(min(s + WIN, last), e1)) if T.alive(s - 1, e1) else None
        op["new_enemy_spike_near_e1"] = [[q, list(p)] for q, p in T.new_spikes_near({tuple(e1)}, tuple(e1), s, s + WIN)][:4]
    else:
        op.update({"given_to_other": False, "local_hit": False, "swap": False})
        op["given_to_w1_again_or_nobody"] = "to=%s" % (dt["to"] if dt else "?")
    res["ore"] = op
    # opponent reaction facts in the scene after the first skip (spikes within Chebyshev 1 of the ore, spikes elsewhere within 6, enemy builders within 5), arm vs counterfactual
    rx = {}
    for nm, ore in (("e1", e1), ("e2", tuple(fr["e2"]) if fr.get("e2") else None)):
        if ore is not None:
            rx[nm] = {"arm_40": R.reaction(T, tuple(ore), set(), s + 1, s + WIN), "cf_40": R.reaction(C, tuple(ore), set(), s + 1, s + WIN) if C is not T else None}
    res["reaction"] = rx
    res["trial_hit"] = bool(fr.get("local_hit") or op.get("local_hit"))
    res["trial_swap_only"] = bool((fr.get("swap") or op.get("swap")) and not res["trial_hit"])
    return res


def analyze_view(g, T, P, C, Pc, r_cf_div, srv_path, cf_path, with_harm):
    c, rows = counts(g, P)
    return {"counts": dict(c), "skips": rows[:0], "first_skip_round": min([x[0] for x in P["skip"]], default=None),
            "trial": trial(g, T, P, C, Pc, r_cf_div, srv_path, cf_path, with_harm), "n_marks": len(P["mark"])}, rows


def one(g):
    import traceback
    try:
        run = json.load(open(os.path.join(HERE, "runs", g["gid"] + ".json")))
        work = os.path.join(WORK, g["gid"])
        pr = run["pairs"]["nop5"]
        ours = g["seat"]
        Ps = parse(os.path.join(work, "rec_pkg1log.err"))
        out = {"gid": g["gid"], "team": g["team"], "map": g["map"], "seat": ours, "r_div_nop5": run["r_div"]["nop5log"], "pair": {k: v for k, v in pr.items() if k != "result"}}
        T = R.Truth(g["path"], ours)
        if pr.get("react_from") is None:
            C, Pc, cfp = T, Ps, g["path"]
        else:
            cfp = os.path.join(work, pr["cf_react_replay"])
            C, Pc = R.Truth(cfp, ours), parse(cfp[:-len(".replay26")] + ".err")
        out["server_view"], rows = analyze_view(g, T, Ps, C, Pc, pr["r_div_cf"], g["path"], cfp, True)
        out["skip_rows"] = [dict(x, ore=list(x["ore"])) for x in rows]
        if pr.get("react_from") is not None:
            ap = os.path.join(work, pr["arm_react_replay"])
            TA = R.Truth(ap, ours)
            out["samepuppet_view"], _ = analyze_view(g, TA, parse(ap[:-len(".replay26")] + ".err"), C, Pc, pr["r_part"], ap, cfp, False)
        return out, None
    except Exception:
        return {"gid": g["gid"]}, traceback.format_exc()[-1500:]


def main():
    import argparse, multiprocessing as mp
    ap = argparse.ArgumentParser(); ap.add_argument("--jobs", type=int, default=4); ap.add_argument("--only", nargs="*")
    a = ap.parse_args()
    assert a.jobs <= 4
    gs, _ = common.load26()
    assert all(not g["holdout"] and g["map"] not in common.SEEN_FORBID for g in gs)
    gs = [g for g in gs if os.path.isfile(os.path.join(HERE, "runs", g["gid"] + ".json"))]
    if a.only:
        gs = [g for g in gs if any(g["gid"].startswith(o) for o in a.only)]
    print("$ python3 -I experiments/2026-11-26-arg10-material/p5_26.py (%d games)" % len(gs), flush=True)
    out = []
    with mp.Pool(a.jobs) as pool:
        for r, err in pool.imap_unordered(one, gs):
            if err:
                print("EXIT 1", r["gid"], err, flush=True)
            else:
                sv = r["server_view"]
                t = sv["trial"]
                print("ok %s %s %s skips=%s first_skip=%s trial_hit=%s" % (r["gid"][:8] + r["gid"][-2:], r["team"], r["map"], sv["counts"].get("skip"), sv["first_skip_round"], t and t["trial_hit"]), flush=True)
                out.append(r)
    json.dump(sorted(out, key=lambda r: r["gid"]), open(os.path.join(HERE, "p5_26.json"), "w"), indent=1, default=str)


if __name__ == "__main__":
    main()
