"""FOLD20 facts per server game (docs/selection-argument-9.md 16.2, 13' 7): firing (DL strike/fold fold_start/fold_end), start and duration
misfires from the TRUE counts (replay: own / enemy harvesters standing on titanium ore), the stale-enemy-count branch (the bot's own count of enemy
titanium harvesters, FOLDDBG lines of the diagnostic copy fold_log, above the true count = a dead enemy harvester kept) counted separately.
Reuses m9.e3_analyze unchanged (misfire_start = true mine >= theirs at the start snapshot; misfire_duration = longest run of rounds with true mine >=
theirs > 4 = FLOW_WINDOW) and adds the strict reading (mine > theirs) of the duration, and the counterfactual facts of measure9.e3_cf (copied) for the
first fold of a game when the masked r_div exists.
  python3 -I experiments/2026-11-26-arg9b-material/fold10.py -> fold10.json"""
import json, os, sys, traceback
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common10 as common
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-25-arg9-material"))
import m9   # noqa: E402
import losstag, decode   # noqa: E402
from lib import other, at   # noqa: E402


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
    pa, la = phases(arm_local, seat, ga.core[seat]); pc, lc = phases(cf_local, seat, gc.core[seat])
    out["layout_arm"], out["layout_cf"] = la, lc
    da, dc = deps_of(pa), deps_of(pc)
    out["arm_departures"], out["cf_departures"] = da[:6], dc[:6]
    din = [d for d in dc if s <= d <= e]
    out["cf_departs_in_window"] = din[0] if din else None
    out["arm_departs_in_window"] = next((d for d in da if s <= d <= e), None)
    if din:
        d = din[0]; mx = 0; ret = None; place = fire = None
        for r in range(d, len(pc)):
            p = pc[r] or 0; mx = max(mx, p)
            if p >= 2 and place is None: place = r
            if p >= 3 and fire is None: fire = r
            if r > d and p == 0 and ret is None:
                ret = r; break
        out["cf_max_phase_before_return"] = mx; out["cf_place_round"], out["cf_fire_round"], out["cf_return_to_prep"] = place, fire, ret
        D = decode.decode(cf_local, False)
        hp = [D["rounds"][r][en]["core_hp"] for r in range(len(D["rounds"]))]
        out["cf_enemy_core_min_hp_after"] = min(hp[d:]) if d < len(hp) else None
        out["cf_winner"], out["cf_win_condition"], out["cf_turns"] = D["result"]["winner"], D["result"]["win_condition"], D["result"]["turns"]
    def tib(g):
        return sorted(b[0] for i, b in g.born.items() if b[1] == "harvester" and b[4] == seat and g.env.get((b[2], b[3])) == 2 and s <= b[0] <= e)
    out["arm_ti_births_in_window"], out["cf_ti_births_in_window"] = tib(ga), tib(gc)
    return out


def strict_runs(g, seat, rows):
    mine = m9.ti_counts(g, seat); theirs = m9.ti_counts(g, other(seat))
    for row in rows:
        s0 = row["start"]; end = row["end"] if row["end"] is not None else g.n - 1
        run = best = 0; tot = 0
        for r in range(s0, end):
            if mine[min(r, g.n - 1)] > theirs[min(r, g.n - 1)]:
                run += 1; tot += 1; best = max(best, run)
            else:
                run = 0
        row["lead_strict_longest_run"] = best; row["lead_strict_total"] = tot; row["misfire_duration_strict"] = best > 4
        row["misfire_start_strict"] = mine[min(s0, g.n - 1)] > theirs[min(s0, g.n - 1)]


def main():
    gs, _ = common.load10()
    assert all(not g["holdout"] and g["map"] not in common.SEEN_FORBID for g in gs)
    out = []
    print("$ python3 -I experiments/2026-11-26-arg9b-material/fold10.py", flush=True)
    for g in sorted([g for g in gs if g["arm"] == "fold"], key=lambda g: (g["team"], g["map"])):
        gid = g["gid"]; seat = g["seat"]
        try:
            run = json.load(open(os.path.join(HERE, "runs", gid + ".json")))
            cfj = json.load(open(os.path.join(HERE, "cf", gid + ".json")))
            W = os.path.join(common.WORK10, gid)
            ga = m9.track(g["path"], seat)
            r = m9.e3_analyze(ga, seat, run, os.path.join(W, "diag.err"))
            strict_runs(ga, seat, r["folds"])
            row = {"gid": gid, "team": g["team"], "map": g["map"], "seat": seat, "rounds": ga.n, "plain_div": run["plain_fidelity"]["first_divergence"],
                   "diag_div": run["diag_fidelity"]["first_divergence"], "r_div": cfj.get("r_div"), "r_div_raw": cfj.get("r_div_raw"), "r_div_kinds": cfj.get("r_div_kinds"),
                   "r_div_slots": cfj.get("r_div_slots"), "e3": r}
            if r["folds"] and cfj.get("r_div") is not None and os.path.isfile(os.path.join(W, "cf_base.replay26")):
                gc = m9.track(os.path.join(W, "cf_base.replay26"), seat, with_acts=False)
                row["e3_cf"] = e3_cf(ga, gc, seat, r["folds"][0], os.path.join(W, "local.replay26"), os.path.join(W, "cf_base.replay26"))
            out.append(row)
            print("ok %s %-12s %-8s seat %s starts=%d ends=%d misstart=%d misdur=%d" % (gid[:8] + gid[-2:], g["team"], g["map"], seat, r["n_starts"], r["n_ends"], r["n_misfire_start"], r["n_misfire_duration"]), flush=True)
        except Exception:
            print("EXIT 1", gid, traceback.format_exc()[-800:], flush=True)
    json.dump(out, open(os.path.join(HERE, "fold10.json"), "w"), indent=1, default=str)

if __name__ == "__main__":
    main()
