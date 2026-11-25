"""Tasks B and D for every fired arm game: python3 -I experiments/2026-11-25-arg8-cf/measure.py [--jobs 4]
Writes meas/<gid>.json (arm local replay = server game; cf replay = counterfactual base from cf.py)."""
import json, multiprocessing as mp, os, sys, traceback
H0 = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, H0); sys.path.insert(0, os.path.join(H0, "..", "2026-11-25-arg8-material"))
import common, lib, m_hold, m_ring, m_risk
from lib import *

OUT = os.path.join(H0, "meas"); os.makedirs(OUT, exist_ok=True)


def hold_scene(ga, gc, seat, takes, rdiv):
    en = other(seat)
    rows = []
    for e in takes:
        if "r_eval" not in e:
            continue
        H = tuple(e["H"]); r0 = e["r"]; rev = e["r_eval"]
        end = e["end"][1]
        row = {"r_fire": r0, "unit": e["unit"], "H": H, "s": e["s"], "r_eval": rev, "first_take_of_H_scene": e["first_take_of_H_scene"],
               "arm_end_round": end, "arm_rounds_held": e["rounds_held"], "arm_end": e["end"][0],
               "arm_game_rounds": ga.n}
        for nm, g in (("arm", ga), ("cf", gc)):
            rr = min(rev, g.n - 1)
            h = m_hold.harv_at(g, rr, H, seat)
            row[nm + "_H_alive"] = bool(h); row[nm + "_H_hp"] = h[1][3] if h else None
            row[nm + "_eval_round_used"] = rr
            row[nm + "_spikes_adjacent"] = len(spikes_near(g, rr, H, en))
            row[nm + "_H_first_gone"] = next((r for r in range(r0, g.n) if not m_hold.harv_at(g, r, H, seat)), None)
            row[nm + "_heals_on_H_to_arm_end"] = sum(m_hold.hheal(g, r, H, seat) for r in range(r0, min(g.n, end + 1)))
        row["r_fire_before_r_div"] = r0 < rdiv
        row["differs"] = (row["arm_H_alive"] != row["cf_H_alive"]) or (row["arm_H_hp"] != row["cf_H_hp"]) or \
            (row["arm_heals_on_H_to_arm_end"] != row["cf_heals_on_H_to_arm_end"])
        rows.append(row)
    return rows


def ring_scene(ga, gc, seat, fires, rdiv):
    en = other(seat)
    r0, label, u, O, ch = sorted(fires)[0]
    O = tuple(O)
    row = {"ore": O, "r_fire": r0, "r_div": rdiv}
    for nm, g in (("arm", ga), ("cf", gc)):
        life = m_ring.our_harvester_life(g, O, seat)
        row[nm + "_harvester_life"] = life
        lost = next((d for (b, d, i, c) in life if d is not None), None)
        row[nm + "_first_loss_round"] = lost
        row[nm + "_first_loss_cause"] = next((c for (b, d, i, c) in life if d is not None), None)
        row[nm + "_n_rounds"] = g.n
        sp = [(g.born[i][0], i) for i, s in at(g, g.n - 1).items() if False]
        births = sorted(b[0] for i, b in g.born.items() if b[1] == "spike" and b[4] == en and cheb((b[2], b[3]), O) <= 1 and (b[2], b[3]) != O)
        row[nm + "_enemy_spike_births_cheb1"] = births[:5]
        row[nm + "_Ti_r100"] = ga.ti[min(100, g.n - 1)][seat] if False else g.ti[min(100, len(g.ti) - 1)][seat]
        row[nm + "_Ti_collected_r100"] = g.tic[min(100, len(g.tic) - 1)][seat]
    cl = row["cf_first_loss_round"]
    if cl is not None:
        row["arm_H_alive_at_cf_loss"] = bool(m_hold.harv_at(ga, min(cl, ga.n - 1), O, seat))
        row["arm_enemy_spike_before_cf_loss"] = any(b <= cl for b in row["arm_enemy_spike_births_cheb1"])
        row["cf_enemy_spike_before_cf_loss"] = any(b <= cl for b in row["cf_enemy_spike_births_cheb1"])
    row["Ti_r100_arm_minus_cf"] = row["arm_Ti_r100"] - row["cf_Ti_r100"]
    row["differs"] = (row["arm_first_loss_round"] != row["cf_first_loss_round"]) or row["Ti_r100_arm_minus_cf"] != 0
    return row


def risk_scene(ga, gc, seat, fires, rdiv, loga, logc):
    rows = []
    for (r0, label, u, O, ch) in sorted(fires):
        O = tuple(O)
        a = m_risk.line_of(ga, seat, u, O, r0, loga)
        c = m_risk.line_of(gc, seat, u, O, r0, logc)
        row = {"r_fire": r0, "unit": label, "ore": O, "r_fire_before_r_div": r0 < rdiv, "arm": a, "cf": c,
               }
        row["first_connected_arm"] = a.get("first_connected"); row["first_connected_cf"] = c.get("first_connected")
        row["differs"] = (a.get("tiles"), a.get("killed_by_spike"), a.get("first_connected")) != (c.get("tiles"), c.get("killed_by_spike"), c.get("first_connected"))
        row["detour_added_tiles"] = (a.get("n_plan_tiles") - c.get("n_plan_tiles")) if a.get("n_plan_tiles") is not None and c.get("n_plan_tiles") is not None else None
        rows.append(row)
    return rows


def one(gid):
    try:
        cf = json.load(open(os.path.join(H0, "cf", gid + ".json")))
        arm, seat = cf["arm"], cf["seat"]
        W = os.path.join(common.WORK, gid)
        ga = track(os.path.join(W, "local.replay26"), seat)
        gc = track(os.path.join(W, "cf_base.replay26"), seat) if os.path.isfile(os.path.join(W, "cf_base.replay26")) else None
        log = parse_log(os.path.join(W, "armlog.err"))
        fires = cf["fires"]
        cache = {}
        res = {"gid": gid, "arm": arm, "team": cf["team"], "map": cf["map"], "seat": seat, "r_div": cf.get("r_div"), "r_fire": cf["r_fire"],
               "n_fires": len(fires), "arm_rounds": ga.n, "cf_rounds": gc.n if gc else None}
        if arm == "hold":
            res["b"] = m_hold.analyze(ga, seat, fires, log, cache)
            res["n_log_takes"] = sum(1 for p in log if p[2] == "take")
            res["d"] = hold_scene(ga, gc, seat, res["b"]["takes"], cf["r_div"]) if gc else None
        elif arm == "ring":
            res["b"] = m_ring.analyze(ga, seat, fires, log, cache)
            res["d"] = ring_scene(ga, gc, seat, fires, cf["r_div"]) if gc else None
        else:
            res["b"] = m_risk.analyze(ga, seat, fires, log, cache)
            res["n_log_detours"] = sum(1 for p in log if p[2] == "detour")
            res["d"] = risk_scene(ga, gc, seat, fires, cf["r_div"], log, parse_log(os.path.join(W, "cflog.err"))) if gc else None
        json.dump(res, open(os.path.join(OUT, gid + ".json"), "w"), indent=1, default=str)
        return gid, None
    except Exception:
        return gid, traceback.format_exc()[-600:]


if __name__ == "__main__":
    ids = sorted(f[:-5] for f in os.listdir(os.path.join(H0, "cf")))
    if len(sys.argv) > 1 and sys.argv[1] != "--jobs":
        ids = [i for i in ids if any(i.startswith(a) for a in sys.argv[1:])]
    print("$ python3 -I experiments/2026-11-25-arg8-cf/measure.py (%d games)" % len(ids), flush=True)
    with mp.Pool(4) as pool:
        for gid, err in pool.imap_unordered(one, ids):
            if err:
                print("EXIT 1", gid, err, flush=True)
            else:
                print("ok", gid[:8] + gid[-2:], flush=True)
