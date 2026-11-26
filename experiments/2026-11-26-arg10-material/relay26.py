"""P1 facts per server game of window v26 (docs/selection-argument-10.md 14.2, and 16.3 of docs/selection-argument-9.md where 14 points to it). No verdict:
this writes the facts and the codes the pre-registered rules define; the main session judges.
Truth = a replay (full information; snapshot r = state after turn r; the builder's turn r acts on snapshot r-1). The bot's R3S lines come from the
pkg1log record run (identical to the server game when run26's identity is null). Two views, both against the counterfactual "PKG1 vs PKG1_NOP1"
(P1 off, P5 on = nop1log; run26.py: both arms play the react puppet from min(r_div) - 1):
  server    arm = the server game itself (record-run log); counterfactual C = nop1log react game (C = the arm itself when the P1-off record run
            does not leave the server game: "same_game")
  samepuppet arm = the pkg1log react game of the pair (the puppet reacts to the arm as to the counterfactual); counterfactual as above
Per act: code (reason codes below), r_c, stay, counterfactual facts, per first act also cost and reaction facts. Reason codes of an act:
  reconnected_stays (r_c found, connected r_c..r_c+4)  stay_fail_explained / stay_fail_unexplained (arg 9 16.3 3)
  explained:   interrupted, race_lost_explained (14.2 2: a conveyor of mine, born in the act's rounds by another builder, stands on a bundle tile in
               another direction at the stop), occupied_enemy, nopath, spike_new, outside_missing, end, gameover, h_dead_truth, deliv_connected
               (14.2 5: the stop round's truth has H connected to the core)
  unexplained: race_lost_no_new_belt, deliv_misfire (14.2 5, truth: H not connected at the stop round), late (14.2 4: W counted without pauses),
               other-dir, cannot, nostand, ti, done_not_connected, spike_old_or_none, occupied_other, h_dead_truth_alive, concurrent_start_collision,
               already_connected_at_start(<code>), unlisted:<why>
  python3 -I experiments/2026-11-26-arg10-material/relay26.py [--jobs 4] -> relay26.json"""
import argparse, json, multiprocessing as mp, os, sys, traceback
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common26 as common  # noqa: E402
import relay10 as R  # noqa: E402  (arg9b: parse, walk_path, Truth, reaction, removal_info)
import scene  # noqa: E402
from lib import cheb  # noqa: E402

WORK = common.WORK26
STAY, HOR, DELIV = R.STAY, R.HOR, R.DELIV
xy = R.xy


def load_truth(path, ours):
    return R.Truth(path, ours)


RXE = __import__("re").compile(r"^DL commit relay end r(\d+) b\S+@\d+ u(-?\d+) (\d+),(\d+) .*?used=(\d+) paused=(\d+) pauses=(\d+)")


def dl_ends(errpath):
    """(uid, (hx, hy)) -> [(end round, used, paused)] from the `DL commit relay end` lines."""
    out = {}
    for l in open(errpath, errors="replace"):
        m = RXE.match(l)
        if m:
            out.setdefault((int(m.group(2)), (int(m.group(3)), int(m.group(4)))), []).append((int(m.group(1)), int(m.group(5)), int(m.group(6))))
    return out


def analyze_view(g, T, L, C, r_cf_div, errpath):
    DLE = dl_ends(errpath)
    ours = g["seat"]
    res = {"rounds": T.G.n, "cf_same_game": C is T}
    fires = [e for e in L if e["ev"] == "fire"]
    acts, open_ = [], {}
    for e in L:
        key = (e["u"], e.get("h"))
        if e["ev"] == "act":
            fl = [f for f in fires if f["u"] == e["u"] and f.get("h") == e.get("h") and f["r"] <= e["r"]]
            a = {"u": e["u"], "h": xy(e["h"]), "r0": e["r"], "k": int(e["k"]), "walk": int(e["walk"]), "W": int(e["W"]), "pos": e["pos"],
                 "bundle": [list(t[0]) for t in (fl[-1]["tiles"] if fl else [])], "builds": [], "why": "gameover", "note": "", "stop": None}
            acts.append(a); open_[key] = a
        elif e["ev"] == "build" and key in open_:
            a = open_[key]; r = e["r"]; t = xy(e["t"]); h = a["h"]
            sp1 = T.spikes(r - 1); sp0 = T.spikes(r)
            a["builds"].append({"r": r, "t": list(t), "cost": int(e["cost"]), "h_alive": T.alive(r - 1, h),
                                "spike_tile": any(cheb(s, t) <= 1 for s in sp1), "spike_h": any(cheb(s, h) <= 1 for s in sp1),
                                "spike_new_at_r": any((cheb(s, t) <= 1 or cheb(s, h) <= 1) and s not in sp1 for s in sp0),
                                "occ": T.occupant(r - 1, t), "h_connected_r1": T.conn(r - 1, h)})
        elif e["ev"] == "stop" and key in open_:
            a = open_.pop(key); a["why"] = e["why"]; a["note"] = e.get("note", ""); a["stop"] = e["r"]
            for f in ("built", "spent", "tiw", "moves", "waits", "rounds"):
                a[f] = int(e[f])
    last = T.last
    for a in acts:
        h = a["h"]; r0 = a["r0"]
        if a["stop"] is None:
            a["built"] = len(a["builds"]); a["spent"] = sum(b["cost"] for b in a["builds"]); a["rounds"] = last - r0
        a["stop_r"] = a["stop"] if a["stop"] is not None else last
        a["conn_before_r0m1"] = T.conn(r0 - 1, h)
        a["h_alive_r0m1"] = T.alive(r0 - 1, h)
        W = a["W"] if a["W"] >= 0 else a["k"] + 8
        pz = next((p for (rr, u_, p) in DLE.get((a["u"], tuple(h)), []) if rr == a["stop_r"]), 0)
        a["paused_rounds"] = pz
        hi = min(r0 + W + pz, last)       # W counts the used rounds only (pauses excluded): the act's reach in rounds is W + the rounds it was paused
        rc = next((q for q in range(r0, hi + 1) if T.conn(q, h)), None) if not a["conn_before_r0m1"] else None
        a["r_c"] = rc
        a["r_c_late40"] = next((q for q in range(hi + 1, min(r0 + HOR, last) + 1) if T.conn(q, h)), None) if rc is None else None
        a["concurrent_same_H"] = [[b["u"], b["r0"], b["why"]] for b in acts if b is not a and b["h"] == h and b["r0"] <= (a["stop"] if a["stop"] is not None else last)
                                  and (b["stop"] if b["stop"] is not None else last) >= r0]
        a["stay"] = rc is not None and rc + STAY <= last and all(T.conn(q, h) for q in range(rc, rc + STAY + 1))
        a["cf"] = None
        if C is not None and rc is not None:
            q = rc + STAY
            a["cf"] = {"alive_rc4": C.alive(q, h), "conn_rc4": C.conn(q, h), "conn_rc": C.conn(rc, h), "rounds_cf": C.G.n, "rc4_beyond_cf_end": q > C.last}
        # the counterfactual re-links H in [r0, r0 + 40] (the local-react bias of 14.2 6): connected at some round after being cut at r0 - 1
        a["cf_relink_40"] = None
        if C is not None and not a["conn_before_r0m1"]:
            a["cf_relink_40"] = next((q for q in range(r0, min(r0 + HOR, C.last) + 1) if C.conn(q, h) and C.alive(q, h)), None)
        a["h_death_in_act"] = T.h_death(h, r0) if a["h_alive_r0m1"] else None
        if a["h_death_in_act"] is not None and a["h_death_in_act"] > a["stop_r"] + 1:
            a["h_death_in_act"] = None
        why = a["why"]; code = None; detail = None
        bundle = [tuple(t) for t in a["bundle"]]
        builtt = {tuple(b["t"]) for b in a["builds"]}
        sq = min(a["stop_r"], last)
        if rc is not None and a["stay"]:
            code = "reconnected_stays"
        elif rc is not None:
            ri = R.removal_info(T, set(bundle) | builtt, h, rc, rc + STAY)
            ns = T.new_spikes_near(set(bundle) | builtt, h, r0, rc + STAY)
            en_attack = [x for x in ri if "builder_attack by %s" % T.opp in x["cause"]]
            en_spike = [x for x in ri if "spike shot by %s" % T.opp in x["cause"] and ns]
            hdead = T.h_death(h, rc) is not None and T.h_death(h, rc) <= rc + STAY
            hd_en = hdead and any(x["kind"] == "harvester" and ("builder_attack by %s" % T.opp in x["cause"] or ("spike shot by %s" % T.opp in x["cause"] and ns)) for x in ri)
            code = "stay_fail_explained" if (en_attack or en_spike or hd_en) else "stay_fail_unexplained"
            detail = {"removed": ri[:4], "new_spikes": [[q, list(p)] for q, p in ns[:4]], "h_dead_in_window": hdead}
        elif why == "interrupted":
            code = "interrupted"
        elif why == "deliv":
            ok = T.conn(sq, h) and T.alive(sq, h)
            code = "deliv_connected" if ok else "deliv_misfire"
            detail = {"conn_at_stop": T.conn(sq, h), "alive_at_stop": T.alive(sq, h), "conn_before_r0m1": a["conn_before_r0m1"]}
        elif why == "nopath":
            code = "nopath"
        elif why == "end":
            code = "end"
        elif why == "gameover":
            code = "gameover"
        elif why == "race_lost":
            rem = [t for t in bundle if t not in builtt]
            nb = []
            for i, b in T.G.born.items():
                if b[4] == ours and b[1] in ("conveyor", "splitter") and (b[2], b[3]) in set(bundle) and r0 <= b[0] <= sq:
                    nb.append([b[0], [b[2], b[3]]])
            code = "race_lost_explained" if nb else "race_lost_no_new_belt"
            detail = {"new_own_belts_on_bundle": nb[:6], "note": a["note"]}
        elif why == "occupied":
            rem = [t for t in bundle if t not in builtt]
            occ = [(list(t), T.occupant(sq - 1, t)) for t in rem]
            occ = [(t, o) for t, o in occ if o is not None]
            code = "occupied_enemy" if (occ and all(o[1] == T.opp for _, o in occ)) else "occupied_other"
            detail = {"remaining_occupied": [[t, list(o)] for t, o in occ], "remaining": len(rem)}
        elif why == "spike":
            ns = T.new_spikes_near(set(bundle) | builtt, h, r0, sq)
            old = [s for s in T.spikes(r0 - 1) if any(cheb(s, t) <= 1 for t in set(bundle) | builtt) or cheb(s, h) <= 1]
            code = "spike_new" if ns else "spike_old_or_none"
            detail = {"new_spikes": [[q, list(p)] for q, p in ns[:4]], "old_spikes_at_r0m1": [list(s) for s in old[:4]]}
        elif why == "h-dead":
            code = "h_dead_truth" if a["h_death_in_act"] is not None else "h_dead_truth_alive"
        elif why in ("other-dir", "cannot", "nostand", "late", "ti"):
            code = why
            if why == "late":
                detail = {"W": a["W"], "rounds": a.get("rounds")}
        elif why == "done":
            rl = next((q for q in range(r0 - 2, -1, -1) if T.conn(q, h)), None)
            path = R.walk_path(T.G, rl, h, ours) if rl is not None else None
            if path is None:
                code = "done_not_connected"; detail = {"old_path": None, "note": "no earlier connected snapshot"}
            else:
                own = {(x[1], x[2]) for x in scene.at(T.G, sq).values() if x[0] in ("conveyor", "splitter") and x[4] == ours}
                miss = [t for t in path if t not in own]
                detail = {"old_path_len": len(path), "missing_at_stop": [[list(t), T.occupant(sq, t)] for t in miss[:6]], "n_missing": len(miss), "path_snapshot": rl}
                code = "outside_missing" if miss else "done_not_connected"
        else:
            code = "unlisted:" + why
        if a["conn_before_r0m1"] and code not in ("interrupted", "nopath", "end", "gameover", "occupied_enemy", "spike_new", "h_dead_truth", "deliv_connected", "race_lost_explained"):
            code = "already_connected_at_start(%s)" % code
        if code == "done_not_connected" and a["concurrent_same_H"] and not a["conn_before_r0m1"]:
            detail = dict(detail or {}); detail["concurrent_same_H"] = a["concurrent_same_H"]
            code = "concurrent_start_collision"
        a["code"] = code; a["detail"] = detail
        # a second act on an owned H (14.2 1/3): another act on the same H live at this start
        a["second_act_on_owned_H"] = any(b is not a and b["h"] == h and b["r0"] <= r0 <= (b["stop"] if b["stop"] is not None else last) and (b["r0"], b["u"]) < (r0, a["u"]) for b in acts)
    res["acts"] = acts
    res["n_acts"] = len(acts)
    if acts:
        ordered = sorted(acts, key=lambda a: a["r0"])
        a = ordered[0]
        res["first_act_ties"] = [[b["u"], list(b["h"]), b["code"], b["r_c"]] for b in ordered if b["r0"] == a["r0"]]
        for b in acts:
            b["hit_cf_cut"] = bool(b["r_c"] is not None and b["stay"] and b["cf"] and b["cf"]["alive_rc4"] and not b["cf"]["conn_rc4"] and not b["cf"]["rc4_beyond_cf_end"])
            b["hit_cf_dead"] = bool(b["r_c"] is not None and b["stay"] and b["cf"] and not b["cf"]["alive_rc4"] and not b["cf"]["rc4_beyond_cf_end"])
            b["not_distinguishable_cf_conn"] = bool(b["r_c"] is not None and b["stay"] and b["cf"] and b["cf"]["conn_rc4"])
            b["cf_ends_early"] = bool(b["r_c"] is not None and b["stay"] and b["cf"] and b["cf"]["rc4_beyond_cf_end"])
        fa = {"u": a["u"], "h": a["h"], "r0": a["r0"], "W": a["W"], "k": a["k"], "why": a["why"], "note": a["note"], "code": a["code"], "r_c": a["r_c"], "stay": a["stay"],
              "cf": a["cf"], "stop_r": a["stop_r"], "detail": a["detail"], "built": a["built"], "spent": a["spent"], "rounds": a["rounds"],
              "hit_cf_cut": a["hit_cf_cut"], "hit_cf_dead": a["hit_cf_dead"], "not_distinguishable_cf_conn": a["not_distinguishable_cf_conn"],
              "cf_relink_40": a["cf_relink_40"], "cf_ends_early": a["cf_ends_early"], "conn_before_r0m1": a["conn_before_r0m1"]}
        if a["r_c"] is not None and a["stay"]:
            cfre = next((q for q in range(a["r0"], C.last + 1) if C.conn(q, a["h"]) and C.alive(q, a["h"])), None) if C is not T else None
            hd = T.h_death(a["h"], a["r_c"])
            ends = [x for x in (cfre, hd, (r_cf_div + HOR) if r_cf_div is not None else None, last) if x is not None]
            hz = min(ends)
            held_c = 0
            for q in range(a["r_c"], hz + 1):
                if T.conn(q, a["h"]) and T.alive(q, a["h"]):
                    held_c += 1
                else:
                    break
            held_any = sum(1 for q in range(a["r_c"], hz + 1) if T.conn(q, a["h"]) and T.alive(q, a["h"]))
            fa["cost"] = {"horizon": hz, "horizon_parts": {"cf_reconnect": cfre, "h_death": hd, "r_div_plus_40": (r_cf_div + HOR) if r_cf_div is not None else None, "last": last},
                          "held_consecutive": held_c, "held_any": held_any, "delivered_ti": held_c * DELIV, "spent_ti": a["spent"], "act_rounds": a["rounds"],
                          "builder_delay_ti": a["rounds"] * DELIV, "cost_ti": a["spent"] + a["rounds"] * DELIV,
                          "cost_gt_delivered": (a["spent"] + a["rounds"] * DELIV) > held_c * DELIV}
        rl = next((q for q in range(a["r0"] - 2, -1, -1) if T.conn(q, a["h"])), None)
        old_tiles = set(R.walk_path(T.G, rl, a["h"], ours) or []) if rl is not None else set()
        lo = (r_cf_div if r_cf_div is not None else a["r0"])
        tiles = old_tiles | {tuple(t) for t in a["bundle"]}
        fa["reaction_arm_40"] = R.reaction(T, a["h"], tiles, lo + 1, lo + HOR)
        fa["reaction_cf_40"] = R.reaction(C, a["h"], tiles, lo + 1, lo + HOR) if C is not T else None
        res["first_act_info"] = fa
    B = [(a, b) for a in acts for b in a["builds"]]
    res["builds"] = len(B)
    res["build_misfire"] = [{"u": a["u"], "h": a["h"], "r": b["r"], "t": b["t"], "h_dead": not b["h_alive"], "spike_tile": b["spike_tile"], "spike_h": b["spike_h"],
                             "occupied": b["occ"], "spike_new_at_r": b["spike_new_at_r"]} for a, b in B if (not b["h_alive"] or b["spike_tile"] or b["spike_h"] or b["occ"] is not None)]
    res["build_new_at_r_only"] = sum(1 for a, b in B if b["spike_new_at_r"] and not (b["spike_tile"] or b["spike_h"]))
    return res


def analyze(g):
    gid = g["gid"]; ours = g["seat"]
    run = json.load(open(os.path.join(HERE, "runs", gid + ".json")))
    work = os.path.join(WORK, gid)
    pr = run["pairs"]["nop1"]
    out = {"gid": gid, "team": g["team"], "map": g["map"], "seat": ours, "r_div_nop1": run["r_div"]["nop1log"], "pair": {k: v for k, v in pr.items() if k != "result"},
           "identity_ok": run["identity_pkg1"][-1]["first_divergence"] is None and run["identity_pkg1log"]["first_divergence_vs_server"] is None}
    Ls = R.parse(os.path.join(work, "rec_pkg1log.err"))
    if not any(e["ev"] == "act" for e in Ls):
        out["acts_server"] = 0
        return out
    T = load_truth(g["path"], ours)
    if pr.get("react_from") is None:
        C = T; Cnote = "same_game (P1-off record run does not leave the server game)"
    else:
        C = load_truth(os.path.join(work, pr["cf_react_replay"]), ours); Cnote = "nop1log react from %d" % pr["react_from"]
    out["cf_kind"] = Cnote
    out["server_view"] = analyze_view(g, T, Ls, C, pr["r_div_cf"], os.path.join(work, "rec_pkg1log.err"))
    if pr.get("react_from") is not None:
        pa = os.path.join(work, pr["arm_react_replay"])
        TA = load_truth(pa, ours)
        LA = R.parse(pa[:-len(".replay26")] + ".err")
        out["samepuppet_view"] = analyze_view(g, TA, LA, C, pr["r_part"], pa[:-len(".replay26")] + ".err")
    return out


def one(g):
    try:
        return analyze(g), None
    except Exception:
        return {"gid": g["gid"]}, traceback.format_exc()[-1500:]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--jobs", type=int, default=4); ap.add_argument("--only", nargs="*")
    a = ap.parse_args()
    assert a.jobs <= 4
    gs, _ = common.load26()
    assert all(not g["holdout"] and g["map"] not in common.SEEN_FORBID for g in gs)
    gs = [g for g in gs if os.path.isfile(os.path.join(HERE, "runs", g["gid"] + ".json"))]
    if a.only:
        gs = [g for g in gs if any(g["gid"].startswith(o) for o in a.only)]
    print("$ python3 -I experiments/2026-11-26-arg10-material/relay26.py (%d games)" % len(gs), flush=True)
    out = []
    with mp.Pool(a.jobs) as pool:
        for r, err in pool.imap_unordered(one, gs):
            if err:
                print("EXIT 1", r["gid"], err, flush=True)
            else:
                sv = r.get("server_view") or {}
                print("ok %s %s %s acts=%s first=%s" % (r["gid"][:8] + r["gid"][-2:], r["team"], r["map"], sv.get("n_acts", 0),
                      (sv.get("first_act_info") or {}).get("code")), flush=True)
                out.append(r)
    json.dump(sorted(out, key=lambda r: r["gid"]), open(os.path.join(HERE, "relay26.json"), "w"), indent=1, default=str)


if __name__ == "__main__":
    main()
