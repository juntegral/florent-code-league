"""Item 5 (ㄱ) of the arg11 material: base-record replay with M1 on, docs/selection-argument-11.md 13.3, 14, 7.2 cost rule, 13.5. Re-run of
experiments/2026-11-26-build-pkg2/ga.py (same first_kill / window code) from the current HEAD folders, on the runs of run2g.py (arm = PKG2_NOM2, base =
PKG2_BASE, v20 holdn window, same puppet from FROM). Facts only.
Per game: base run's first spike-killed titanium harvester (tile H, r_death, deciding spike S, r_place, r_shot), read two ways (R = r_death, R = r_shot);
in the ARM run: spike on S in [R, R+9], harvester alive at R+9, blocked (= no spike on S and alive), mine kill (an enemy builder died on our mine next to the
harvester), puppet retries, other spikes, base_alive (= `indistinguishable`: the base harvester also stands at R+9).
Non-blocked cases: the arm's tile history (ring starts on the ore with their end reason, the arm harvester's death and the spike-death branch by the ni27 rules).
Cost quantities (7.2 / 13.5) for each blocked case, horizon = min(the base's harvester on H stands again, the arm's harvester dies, R + 40), from R:
  delivery revived = (rounds in [R, horizon] the arm's harvester on H is connected to the core (graphfeat flow graph) minus the base's) x 2.5
  Ti spent = the ring's mines (rings of the arm on that ore started <= horizon; price floor(6 x (hc + 0.5) / 20) from the DL hc of the mine line: exact scale at that
             moment) + multiplier value (k% x the arm's build spending in [R, horizon], k = those mines; spend = floor(base x scale / 100) with scale reconstructed
             from the replay, builds of one round unordered: approximate) + the builder's job-m rounds x 2.5 (`ring job` lines of those rings)
  cost miss = Ti spent > delivery revived.
  python3 -I experiments/2026-11-27-arg11-material/ga27.py > ga27.md  (also ga27.json)"""
import glob, json, os, re, sys
from collections import Counter, defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common27 as common  # noqa: E402
import lib27 as L  # noqa: E402
import truth  # noqa: E402
import decode  # noqa: E402
import ni27  # noqa: E402
import graphfeat as GF  # noqa: E402

WORK = os.path.join(common.WORK27, "g")
RXR = re.compile(r"PUPPET_RETRY r(\d+) id(\d+) spike at \((\d+), (\d+)\) for \((\d+), (\d+)\)")
TEAMS = ["EMPEROR Tung", "Pantheon", "Torsko", "Cookie SE", "Erebus"]


def first_kill(T, us):
    them = 1 - us
    hp, fires = {}, {}
    for e in T.events:
        if e[1] == "hp" and e[3] < 0:
            hp.setdefault(e[2], set()).add(e[0])
        elif e[1] == "fire":
            fires.setdefault(e[0], []).append(e[2:])
    best = None
    for (x, y), recs in T.blds.items():
        if T.env(x, y) != "ore_titanium":
            continue
        for r0, rr, kind, team, i in recs:
            if kind != "harvester" or team != us or rr is None:
                continue
            dmg = hp.get(i, set())
            if rr not in dmg and rr - 1 not in dmg:
                continue
            ok = False
            for q in (rr, rr - 1):
                for fx, fy, tx, ty in fires.get(q, ()):
                    b = T.at(fx, fy, q)
                    if b and b[0] == "spike" and b[1] == them and max(abs(fx - x), abs(fy - y)) == 1:
                        ok = True
            if not ok:
                continue
            if best is not None and best[3] <= rr:
                continue
            S = None
            for q in range(r0, rr + 1):
                for fx, fy, tx, ty in fires.get(q, ()):
                    if (tx, ty) == (x, y):
                        b = T.at(fx, fy, q)
                        if b and b[0] == "spike" and b[1] == them:
                            S = (fx, fy, q, T.byid[b[2]][0])
                            break
                if S:
                    break
            if S is None:
                continue
            best = (x, y, r0, rr, (S[0], S[1]), S[3], S[2])
    return best


def window(T, R, x, y, S, us, ret):
    them = 1 - us
    out = {}
    sp = None
    for q in range(R, R + 10):
        b = T.at(S[0], S[1], q)
        if b and b[0] == "spike" and b[1] == them:
            sp = q
            break
    out["spike_on_S"] = sp
    h = T.at(x, y, R + 9)
    out["h_alive"] = bool(h and h[0] == "harvester" and h[1] == us)
    out["blocked"] = sp is None and out["h_alive"]
    mk = 0
    for e in T.events:
        if e[1] == "mine" and e[0] <= R + 9 and max(abs(e[4] - x), abs(e[5] - y)) == 1:
            m = T.byid.get(e[2])
            if m and m[3] == us and T.bot_team.get(e[3]) == them:
                mk += 1
    out["mine_kill"] = mk
    out["retries"] = [t for t in ret if t[0] <= R + 9 and (t[2] == S or max(abs(t[1][0] - x), abs(t[1][1] - y)) == 1)]
    other = set()
    for q in range(R - 9, R + 10):
        for sx, sy, i in T.spikes_near(x, y, q, them):
            if (sx, sy) != S:
                other.add((sx, sy))
    out["other_spike"] = sorted(other)
    return out


def conn_rounds(path, seat, tile, a, b):
    """{round: bool}: our harvester on tile is in the flow-graph reach of the core, state after turn r, for r in [a, b]."""
    out = {}
    for st in GF.iter_states(path):
        if st.r >= a:
            g = GF.flow_graph(st, seat)
            reach = GF._reach_core(g)
            out[st.r] = (tile in reach and g["nodes"].get(tile) == "harvester")
        if st.r >= b:
            break
    return out


def explain_nonblocked(GA, O, R, S, rings_on_O):
    """Facts about the arm's tile history for a case that is not blocked."""
    T = GA.T
    out = {"arm_rings_on_ore": [(r["r0"], r["end_r"], r["why"], r["k"]) for r in rings_on_O]}
    hs = GA.harvesters(O)
    out["arm_harvesters"] = [(h[0], h[1]) for h in hs]
    cur = [h for h in hs if h[0] <= R + 9 and (h[1] is None or h[1] > R)]
    if not hs:
        out["arm_case"] = "no_arm_harvester_on_ore"
        return out
    sdl = [GA.spike_death(h, O) for h in hs]
    out["arm_spike_deaths"] = [sd and {"S": sd["S"], "r_place": sd["r_place"], "r_death": sd["r_death"]} for sd in sdl]
    for h, sd in zip(hs, sdl):
        if sd is not None and sd["r_death"] <= R + 9 and sd["r_death"] >= R - 9:
            ring = None
            for r in rings_on_O:
                if r["r0"] <= sd["r_place"]:
                    ring = r
            done = [r for r in rings_on_O if r["why"] == "done" and r["end_r"] is not None]
            if done and min(done, key=lambda r: r["end_r"])["end_r"] <= sd["r_place"]:
                b, info = ni27.hole_branch(GA, {"O": O}, sd, min(done, key=lambda r: r["end_r"]))
                out["arm_branch"] = ("complete:" + b, info)
            else:
                b, info = ni27.open_branch(GA, {"O": O}, sd, ring)
                out["arm_branch"] = ("open:" + b, info)
            out["arm_case"] = "arm_harvester_died_by_spike_near_R"
            return out
    out["arm_case"] = "arm_harvester_alive_or_other(%s)" % [(h[0], h[1]) for h in cur]
    return out


def main():
    print("$ python3 -I experiments/2026-11-27-arg11-material/ga27.py > experiments/2026-11-27-arg11-material/ga27.md\n")
    rows = []
    for f in sorted(glob.glob(os.path.join(HERE, "runs_g", "*_game_*.json"))):
        g = json.load(open(f))
        pp = g["pair"]
        work = os.path.join(WORK, g["gid"])
        us = 0 if g["seat"] == "A" else 1
        assert g["map"] not in common.SEEN_FORBID
        ref_path = os.path.join(work, pp["ref_run"] + ".replay26")
        TB = truth.Truth(ref_path)
        k = first_kill(TB, us)
        row = {"gid": g["gid"], "team": g["team"], "map": g["map"], "seat": g["seat"], "from": pp["react_from"], "r_part": pp["r_part"], "kill": k}
        if k is not None:
            x, y, r0, rd, S, rpl, rsh = k
            arm = os.path.join(work, pp["arm_run"])
            gdict = {"seat": g["seat"], "gid": g["gid"]}
            GA = L.Game(gdict, arm + ".replay26", arm + ".err")
            TA = GA.T
            ov = decode.overlays(arm + ".replay26")
            ret = []
            for r, i, txt in ov["stdout"]:
                for m in RXR.finditer(txt):
                    ret.append((int(m.group(1)), (int(m.group(3)), int(m.group(4))), (int(m.group(5)), int(m.group(6)))))
            b = TA.at(S[0], S[1], rpl - 1)
            row["arm_mine_on_S_before"] = bool(b and b[0] == "mine" and b[1] == us)
            row["arm_h_at_place"] = bool((lambda h: h and h[0] == "harvester" and h[1] == us)(TA.at(x, y, rpl)))
            rings_on_O = [r for r in GA.rings if r["O"] == (x, y)]
            st = rings_on_O[0]["r0"] if rings_on_O else None
            row["arm_ring_start"] = st
            row["rings_on_O"] = [(r["r0"], r["end_r"], r["why"], r["k"]) for r in rings_on_O]
            scale = L.scale_series(GA)
            for name, R in (("death", rd), ("shot", rsh)):
                w = window(TA, R, x, y, S, us, ret)
                hb = TB.at(x, y, R + 9)
                w["base_alive"] = bool(hb and hb[0] == "harvester" and hb[1] == us)
                if w["blocked"]:
                    # horizon
                    hz = R + 40
                    for q in range(R + 1, R + 41):
                        hbq = TB.at(x, y, q)
                        if q > rd and hbq and hbq[0] == "harvester" and hbq[1] == us:
                            hz = min(hz, q)
                            break
                    ad = None
                    for q in range(R, R + 41):
                        ha = TA.at(x, y, q)
                        if not (ha and ha[0] == "harvester" and ha[1] == us) and q > R:
                            ad = q
                            break
                    if ad is not None:
                        hz = min(hz, ad)
                    hz = min(hz, TA.turns - 1, TB.turns - 1)
                    ca = conn_rounds(arm + ".replay26", g["seat"], (x, y), R, hz)
                    cb = conn_rounds(ref_path, g["seat"], (x, y), R, hz)
                    na, nb = sum(ca.values()), sum(cb.values())
                    mines = []
                    for rg in rings_on_O:
                        if rg["r0"] <= hz:
                            for (rr_, at, kvm) in rg["mines"]:
                                if rr_ <= hz:
                                    mines.append((rr_, at, (6 * int(kvm["hc"]) + 3) // 20))
                    mine_ti = sum(m[2] for m in mines)
                    kk = len(mines)
                    spend = L.spend(GA, scale, R, hz)
                    mult = kk * spend / 100.0
                    jobs = sum(1 for rg in rings_on_O if rg["r0"] <= hz for (rr_, kd) in rg["jobs"] if rr_ <= hz)
                    revived = (na - nb) * 2.5
                    spent = mine_ti + mult + jobs * 2.5
                    w["cost"] = {"horizon": [R, hz], "arm_connected_rounds": na, "base_connected_rounds": nb, "revived_delivery": revived,
                                 "mines": len(mines), "mine_ti": mine_ti, "k_pct": kk, "arm_spend_in_horizon": spend, "multiplier_ti": round(mult, 1),
                                 "job_m_rounds": jobs, "job_ti": jobs * 2.5, "spent": round(spent, 1), "cost_miss": spent > revived}
                else:
                    w["nonblocked"] = explain_nonblocked(GA, (x, y), R, S, rings_on_O)
                row[name] = w
        rows.append(row)
    print("| game | opponent | map | FROM / r_part | base: H tile, born, r_death; S, r_place, r_shot | arm ring start | arm mine on S at r_place-1 | arm H at r_place | R=death: spike on S / H alive / blocked / mine kill / retries / other spikes / base alive | R=shot: same |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    C = Counter()
    by = defaultdict(Counter)
    for r in rows:
        C["games"] += 1
        k = r["kill"]
        if k is None:
            print("| %s | %s | %s | %s / %s | none | | | | | |" % (r["gid"][:8] + r["gid"][-2:], r["team"], r["map"], r["from"], r["r_part"]))
            continue
        C["with_kill"] += 1
        by[r["team"]]["with_kill"] += 1
        C["arm_mine_on_S_before"] += r["arm_mine_on_S_before"]
        cells = []
        for name in ("death", "shot"):
            w = r[name]
            C[name + "_blocked"] += w["blocked"]
            C[name + "_h_alive"] += w["h_alive"]
            C[name + "_spike_on_S"] += w["spike_on_S"] is not None
            C[name + "_mine_kill_games"] += w["mine_kill"] > 0
            C[name + "_retry_games"] += bool(w["retries"])
            C[name + "_base_alive"] += w["base_alive"]
            by[r["team"]][name + "_blocked"] += w["blocked"]
            by[r["team"]][name + "_base_alive"] += w["base_alive"]
            if w["blocked"]:
                by[r["team"]][name + "_cost_miss"] += w["cost"]["cost_miss"]
                C[name + "_cost_miss"] += w["cost"]["cost_miss"]
            cells.append("%s / %d / %d / %d / %s / %s / %d" % (w["spike_on_S"], w["h_alive"], w["blocked"], w["mine_kill"],
                                                               [(t[0], t[1]) for t in w["retries"]][:3], w["other_spike"][:3], w["base_alive"]))
        print("| %s | %s | %s | %s / %s | (%d,%d) %d %d; (%d,%d) %d %d | %s | %d | %d | %s | %s |" % (
            r["gid"][:8] + r["gid"][-2:], r["team"], r["map"], r["from"], r["r_part"], k[0], k[1], k[2], k[3], k[4][0], k[4][1],
            k[5], k[6], r["arm_ring_start"], r["arm_mine_on_S_before"], r["arm_h_at_place"], cells[0], cells[1]))
    print("\ncounts:", dict(C))
    print("by opponent (blocked / with_kill; blocked cases with cost miss):")
    for t in TEAMS:
        print("-", t, dict(by[t]))
    print("\n## blocked cases: cost quantities (R = r_death reading; the R = r_shot reading is in ga27.json)\n")
    print("| game | opponent | map | horizon | arm / base connected rounds | revived delivery Ti | mines (Ti) | k% x spend = multiplier Ti | job-m rounds (Ti) | spent Ti | cost miss |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for r in rows:
        w = (r.get("death") or {})
        if w.get("blocked"):
            c = w["cost"]
            print("| %s | %s | %s | %s | %d / %d | %.1f | %d (%d) | %d%% x %d = %.1f | %d (%.1f) | %.1f | %s |" % (
                r["gid"][:8] + r["gid"][-2:], r["team"], r["map"], c["horizon"], c["arm_connected_rounds"], c["base_connected_rounds"], c["revived_delivery"],
                c["mines"], c["mine_ti"], c["k_pct"], c["arm_spend_in_horizon"], c["multiplier_ti"], c["job_m_rounds"], c["job_ti"], c["spent"], c["cost_miss"]))
    print("\n## not-blocked cases (R = r_death reading; non-blocked under either reading listed)\n")
    for r in rows:
        if r["kill"] is None:
            continue
        for name in ("death", "shot"):
            w = r[name]
            if not w["blocked"]:
                print("- %s %s %s R=%s: spike_on_S=%s h_alive=%s base_alive=%s mine_kill=%s; %s" % (r["gid"][:8] + r["gid"][-2:], r["team"], r["map"], name, w["spike_on_S"], w["h_alive"],
                      w["base_alive"], w["mine_kill"], json.dumps(w.get("nonblocked"), default=list)))
    json.dump(rows, open(os.path.join(HERE, "ga27.json"), "w"), indent=0, default=list)
    print("EXIT 0")


if __name__ == "__main__":
    main()
