"""Per-game measurements of argument 9 (13, 13'): C1n scene/fires/missed fires/misfires/hit test (holdn), B1 ring facts (ring), E3 fold facts
and counterfactual check (fold). Server replays are the truth; counterfactual base replays come from cf9.py.
  python3 -I experiments/2026-11-25-arg9-material/measure9.py [--jobs 4] [--only gid_prefix ...]
Writes meas/<gid>.json. Failed games print EXIT 1 with the traceback tail."""
import argparse, json, multiprocessing as mp, os, sys, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common9 as common
import m9
from m9 import *   # noqa
import losstag

HERE = common.HERE
OUT = os.path.join(HERE, "meas"); os.makedirs(OUT, exist_ok=True)


def phases(path, seat, core_xy):
    comm = losstag.read_comm(path, seat)
    lay = losstag.detect_layout(comm, core_xy)
    ph = []
    for v in comm:
        ph.append(((v >> 18) & 7) if (lay == "v3" and v is not None and (v >> 24) & 1) else None)
    return ph, lay


def deps_of(ph):
    return [r for r in range(1, len(ph)) if (ph[r] or 0) >= 1 and (ph[r - 1] or 0) == 0]


def e3_cf(ga, gc, seat, fold_row, arm_local, cf_local):
    en = other(seat)
    s = fold_row["start"]; e = fold_row["end"] if fold_row["end"] is not None else ga.n - 1
    out = {"window": [s, e]}
    pa, la = phases(arm_local, seat, ga.core[seat])
    pc, lc = phases(cf_local, seat, gc.core[seat])
    out["layout_arm"], out["layout_cf"] = la, lc
    da, dc = deps_of(pa), deps_of(pc)
    out["arm_departures"], out["cf_departures"] = da[:6], dc[:6]
    din = [d for d in dc if s <= d <= e]
    out["cf_departs_in_window"] = din[0] if din else None
    out["arm_departs_in_window"] = next((d for d in da if s <= d <= e), None)
    if din:
        d = din[0]
        mx = 0; ret = None; place = fire = None
        for r in range(d, len(pc)):
            p = pc[r] or 0
            mx = max(mx, p)
            if p >= 2 and place is None: place = r
            if p >= 3 and fire is None: fire = r
            if r > d and p == 0 and ret is None:
                ret = r
                break
        out["cf_max_phase_before_return"] = mx
        out["cf_place_round"], out["cf_fire_round"], out["cf_return_to_prep"] = place, fire, ret
        # enemy core hp after d (cf game), and my builders lost in (d, d+80]
        import decode
        D = decode.decode(cf_local, False)
        hp = [D["rounds"][r][en]["core_hp"] for r in range(len(D["rounds"]))]
        out["cf_enemy_core_min_hp_after"] = min(hp[d:]) if d < len(hp) else None
        out["cf_enemy_core_hp_at_d"] = hp[d] if d < len(hp) else None
        out["cf_winner"], out["cf_win_condition"], out["cf_turns"] = D["result"]["winner"], D["result"]["win_condition"], D["result"]["turns"]
        sq = [i for i, s_ in at(gc, d).items() if s_[0] == "builder_bot" and s_[4] == seat]
        lost = sum(1 for i in sq if gc.died.get(i) is not None and gc.died[i] <= d + 80)
        out["cf_builders_alive_at_d"], out["cf_builders_lost_by_d+80"] = len(sq), lost
        out["strike_lost_candidate"] = bool(fire is None or (out["cf_enemy_core_min_hp_after"] is not None and out["cf_enemy_core_min_hp_after"] >= 500))
    # Ti harvesters built during the fold window, arm vs cf
    def tib(g):
        return sorted(b[0] for i, b in g.born.items() if b[1] == "harvester" and b[4] == seat and g.env.get((b[2], b[3])) == 2 and s <= b[0] <= e)
    out["arm_ti_births_in_window"], out["cf_ti_births_in_window"] = tib(ga), tib(gc)
    out["arm_more_ti_harvesters"] = len(out["arm_ti_births_in_window"]) > len(out["cf_ti_births_in_window"])
    return out


def one(gid):
    try:
        gs, _ = common.load9()
        G = {g["gid"]: g for g in gs}
        by = {(g["arm"], g["team"], g["map"]): g for g in gs}
        g0 = G[gid]
        run = json.load(open(os.path.join(HERE, "runs", gid + ".json")))
        seat = g0["seat"]
        W = os.path.join(common.WORK9, gid)
        ga = m9.track(g0["path"], seat)          # server replay = truth
        res = {"gid": gid, "arm": g0["arm"], "team": g0["team"], "map": g0["map"], "seat": seat, "rounds": ga.n,
               "fidelity_first_divergence": run["fidelity"]["first_divergence"], "log_fidelity_first_divergence": run.get("log_fidelity_first_divergence"), "dl_source": run.get("dl_source", "plain")}
        cfp = os.path.join(HERE, "cf", gid + ".json")
        cfj = json.load(open(cfp)) if os.path.isfile(cfp) else None
        err = os.path.join(W, "armlog.err")
        if g0["arm"] == "holdn":
            r = m9.c1n_analyze(ga, seat, run, err)
            res["c1n"] = r
            if r["b"]["takes"]:
                e = sorted(r["b"]["takes"], key=lambda t: t["r"])[0]
                row = sorted(r["takes"], key=lambda t: t["r"])[0]
                gc = None
                cl = os.path.join(W, "cf_base.replay26")
                if cfj and cfj.get("r_div") is not None and os.path.isfile(cl):
                    gc = m9.track(cl, seat, with_acts=False)
                res["c1n_hit"] = m9.c1n_hit(ga, gc, seat, row, e, cfj or {})
        elif g0["arm"] == "ring":
            b = by[("base", g0["team"], g0["map"])]
            bg = m9.track(b["path"], seat, with_acts=False) if b["seat"] == seat else None
            res["b1"] = m9.b1_analyze(ga, seat, run, err, bg)
            res["base_game"] = {"gid": b["gid"], "seat": b["seat"]}
        elif g0["arm"] == "fold":
            r = m9.e3_analyze(ga, seat, run, err)
            res["e3"] = r
            if r["folds"] and cfj and cfj.get("r_div") is not None and os.path.isfile(os.path.join(W, "cf_base.replay26")):
                gc = m9.track(os.path.join(W, "cf_base.replay26"), seat, with_acts=False)
                res["e3_cf"] = e3_cf(ga, gc, seat, r["folds"][0], os.path.join(W, "local.replay26"), os.path.join(W, "cf_base.replay26"))
                res["e3_cf"]["r_div"] = cfj["r_div"]
        json.dump(res, open(os.path.join(OUT, gid + ".json"), "w"), indent=1, default=str)
        return gid, None
    except Exception:
        return gid, traceback.format_exc()[-900:]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--jobs", type=int, default=4); ap.add_argument("--only", nargs="*"); ap.add_argument("--arm", nargs="*")
    a = ap.parse_args()
    gs, _ = common.load9()
    ids = [g["gid"] for g in gs if g["arm"] in (a.arm or ("holdn", "ring", "fold")) and os.path.isfile(os.path.join(HERE, "runs", g["gid"] + ".json"))]
    if a.only:
        ids = [i for i in ids if any(i.startswith(o) for o in a.only)]
    print("$ python3 -I experiments/2026-11-25-arg9-material/measure9.py (%d games)" % len(ids), flush=True)
    with mp.Pool(a.jobs) as pool:
        for gid, err in pool.imap_unordered(one, ids):
            if err:
                print("EXIT 1", gid, err, flush=True)
            else:
                print("ok", gid[:8] + gid[-2:], flush=True)
