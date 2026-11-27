"""Count first for M1' (docs/selection-argument-11.md 15): the gate "ring only a titanium harvester connected to the core" read on the replay truth
(graphfeat flow graph, state after turn r: tile in the core reach and a harvester node). Facts only, no verdict.
  A. the 18 (ㄱ) blocked cases of ga27.json (R = r_death): the arm harvester's connection at the M1' gate round and over [birth, R]; which blocked cases
     M1' keeps; the cost misses among them (ga27 cost numbers unchanged).
  B. the 35 PKG2 server games (ni27 instances, DL of the pkg2log copy): per ring-having titanium harvester the gate round g = the first non-early
     `ring job` round >= its birth (else its birth), connected at g or g+1 (truth); kept instances, ring-complete kept, their spike deaths and
     branches (ni27), the e13 instance; games with >= 1 kept instance (the firing band of M1').
  C. the 35 v20 holdn server games (no M1): our titanium harvesters, connected at birth or birth+1 (lower) / ever while alive (upper), with >= 1 empty
     ring tile at birth; games with >= 1 such harvester.
  D. band: binomial lower 2.5% tail of the count over the 30 non-oresund games (13.6 method).
Held-out games and the eight forbidden maps are refused before any decode (common27 / common9 asserts, graphfeat.refuse_holdout).
  FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-m1p-count/m1p_count.py > experiments/2026-11-27-m1p-count/m1p_count.md  (also m1p_count.json)"""
import json, math, os, sys
from collections import Counter, defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
MAT = os.path.join(HERE, "..", "2026-11-27-arg11-material")
sys.path.insert(0, MAT)
import common27 as common  # noqa: E402  (chdir ROOT)
sys.path.insert(0, os.path.join(common.ROOT, "tools", "replay"))
import graphfeat as GF  # noqa: E402
import common9 as c9  # noqa: E402
import lib27 as L  # noqa: E402
import truth  # noqa: E402
import ni27  # noqa: E402

TEAMS = ["EMPEROR Tung", "Pantheon", "Torsko", "Cookie SE", "Erebus"]
WORK = common.WORK27


def reach_series(path, seat):
    """{r: set of our harvester tiles in the core reach}, state after turn r, every round."""
    out = {}
    for st in GF.iter_states(path):
        g = GF.flow_graph(st, seat)
        rc = GF._reach_core(g)
        out[st.r] = set(t for t in rc if g["nodes"].get(t) == "harvester")
    return out


def core_tiles(path, us):
    """our core's 2 x 2 footprint (doc:897) from the replay map's core list (position = the top-left tile, as dec_claim's core block)."""
    import decode
    rp = decode.read_replay(path)
    out = set()
    for c in rp.get("map", {}).get("cores", []):
        if c.get("team", 0) == us:
            p = c.get("position", {})
            out |= set((p.get("x", 0) + dx, p.get("y", 0) + dy) for dx in (0, 1) for dy in (0, 1))
    assert out, "no core"
    return out


def conn(rs, tile, r):
    return tile in rs.get(r, ())


def gate_round(inst):
    """M1' gate round proxy: the first non-early ring job round of the instance's rings at or after the harvester's birth; else its birth."""
    b = inst["rec"][0]
    js = sorted(rr for rg in inst["rings"] for (rr, kd) in rg["jobs"] if kd != "early" and rr >= b)
    return (js[0] if js else b), bool(js)


def part_a(out):
    rows = json.load(open(os.path.join(MAT, "ga27.json")))
    res = []
    for row in rows:
        k = row["kill"]
        if not k or not row["death"]["blocked"]:
            continue
        x, y, r0, rd = k[0], k[1], k[2], k[3]
        g = json.load(open(os.path.join(MAT, "runs_g", row["gid"] + ".json")))
        assert g["map"] not in common.SEEN_FORBID
        pp = g["pair"]
        arm = os.path.join(WORK, "g", row["gid"], pp["arm_run"])
        GA = L.Game({"seat": row["seat"], "gid": row["gid"]}, arm + ".replay26", arm + ".err")
        rs = reach_series(arm + ".replay26", row["seat"])
        hs = [h for h in GA.harvesters((x, y)) if h[0] <= rd and (h[1] is None or h[1] > rd)]
        if not hs:
            res.append({"gid": row["gid"], "team": row["team"], "map": row["map"], "case": "no_arm_harvester_at_R"})
            continue
        h = hs[0]
        rings = [rg for rg in GA.rings if rg["O"] == (x, y) and rg["r0"] <= rd]
        inst = {"rec": h, "rings": rings}
        gr, from_job = gate_round(inst)
        c_gate = conn(rs, (x, y), gr) or conn(rs, (x, y), gr + 1)
        ser = [conn(rs, (x, y), q) for q in range(h[0], rd + 1)]
        first_c = next((h[0] + i for i, v in enumerate(ser) if v), None)
        c = row["death"]["cost"]
        res.append({"gid": row["gid"], "team": row["team"], "map": row["map"], "H": (x, y), "born": h[0], "R": rd, "gate": gr, "gate_from_job": from_job,
                    "conn_gate": c_gate, "conn_rounds_birth_R": sum(ser), "rounds_birth_R": len(ser), "first_conn": first_c,
                    "conn_at_R": conn(rs, (x, y), rd), "horizon_arm_conn": c["arm_connected_rounds"], "horizon_base_conn": c["base_connected_rounds"],
                    "revived": c["revived_delivery"], "spent": c["spent"], "cost_miss": c["cost_miss"],
                    "early_mines": sum(1 for rg in rings for m in rg["mines"] if m[2].get("early") == "1")})
    out["A"] = res
    print("## A. (ㄱ) blocked cases (R = r_death): the arm harvester's connection (truth)\n")
    print("| game | opponent | map | H | born | gate g (from job) | conn at g/g+1 | conn rounds [born, R] | first conn | conn at R | horizon arm/base conn | revived / spent | cost miss | early mines |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for r in res:
        if "H" not in r:
            print("| %s | %s | %s | %s |" % (r["gid"][:8] + r["gid"][-2:], r["team"], r["map"], r["case"]))
            continue
        print("| %s | %s | %s | %s | %d | %d (%s) | %s | %d / %d | %s | %s | %d / %d | %.1f / %.1f | %s | %d |" % (
            r["gid"][:8] + r["gid"][-2:], r["team"], r["map"], r["H"], r["born"], r["gate"], r["gate_from_job"], r["conn_gate"], r["conn_rounds_birth_R"],
            r["rounds_birth_R"], r["first_conn"], r["conn_at_R"], r["horizon_arm_conn"], r["horizon_base_conn"], r["revived"], r["spent"], r["cost_miss"],
            r["early_mines"]))
    C = Counter()
    by = defaultdict(Counter)
    for r in res:
        if "H" not in r:
            continue
        C["blocked"] += 1
        C["cost_miss"] += r["cost_miss"]
        z = (r["horizon_arm_conn"] == 0 and r["horizon_base_conn"] == 0)
        C["horizon_0_0"] += z
        C["horizon_0_0_and_cost_miss"] += z and r["cost_miss"]
        C["conn_gate"] += r["conn_gate"]
        C["ever_conn_birth_R"] += r["first_conn"] is not None
        C["horizon_0_0_and_conn_gate"] += z and r["conn_gate"]
        C["horizon_0_0_and_ever_conn"] += z and r["first_conn"] is not None
        if r["conn_gate"]:
            C["kept"] += 1
            C["kept_cost_miss"] += r["cost_miss"]
            by[r["team"]]["kept"] += 1
            by[r["team"]]["kept_cost_miss"] += r["cost_miss"]
        by[r["team"]]["blocked"] += 1
    print("\ncounts A:", dict(C))
    print("by opponent A:", {t: dict(by[t]) for t in TEAMS})
    out["A_counts"] = dict(C)
    out["A_by"] = {t: dict(by[t]) for t in TEAMS}


def part_b(out):
    gs, _ = common.load27()
    res = []
    games = defaultdict(Counter)
    for g in gs:
        assert not g["holdout"] and g["map"] not in common.SEEN_FORBID
        GF.refuse_holdout(g["path"], g["map"], g["team_id"])
        G = L.Game(g, g["path"], os.path.join(WORK, g["gid"], "rec_pkg2log.err"))
        rows = {(tuple(r["O"]), r.get("hid")): r for r in ni27.analyse(g, G)}
        rs = reach_series(g["path"], g["seat"])
        gk = games[g["gid"]]
        gk["map_" + g["map"]] = 1
        for inst in ni27.assign(G):
            if inst["orphan"] or inst["rec"] is None:
                gk["abandoned"] += 1
                continue
            O = inst["O"]
            gr, fj = gate_round(inst)
            cg = conn(rs, O, gr) or conn(rs, O, gr + 1)
            h = inst["rec"]
            last = h[1] if h[1] is not None else G.last
            ever = any(conn(rs, O, q) for q in range(h[0], last + 1))
            nr = rows.get((O, h[4]), {})
            d = {"gid": g["gid"], "team": g["team"], "map": g["map"], "O": O, "born": h[0], "death": h[1], "gate": gr, "gate_from_job": fj,
                 "conn_gate": cg, "ever_conn": ever, "complete": nr.get("complete"), "spike_death": nr.get("spike_death"),
                 "branch": nr.get("complete_branch") if nr.get("complete") else nr.get("last_ring_branch"),
                 "ringmine_kill": bool(nr.get("ring_mine_kills")), "stood9": bool(nr.get("stood_alive9_c2")),
                 "early_only": all(kd == "early" for rg in inst["rings"] for (rr, kd) in rg["jobs"])}
            res.append(d)
            gk["inst"] += 1
            gk["kept"] += cg
            gk["kept_complete"] += bool(cg and d["complete"])
    out["B"] = res
    out["B_games"] = {k: dict(v) for k, v in games.items()}
    C = defaultdict(Counter)
    for d in res:
        c = C[d["team"]]
        c["inst"] += 1
        c["conn_gate"] += d["conn_gate"]
        c["ever_conn"] += d["ever_conn"]
        c["complete"] += bool(d["complete"])
        if d["complete"]:
            c["complete_conn_gate"] += d["conn_gate"]
            if d["spike_death"]:
                c["complete_spike"] += 1
                c["complete_spike_conn_gate"] += d["conn_gate"]
                if d["conn_gate"]:
                    c["kept_branch_" + str(d["branch"])] += 1
                else:
                    c["dropped_branch_" + str(d["branch"])] += 1
            if d["conn_gate"]:
                c["kept_ii_a"] += d["ringmine_kill"]
                c["kept_ii_b"] += d["stood9"]
        else:
            if d["spike_death"]:
                c["open_spike"] += 1
                c["open_spike_conn_gate"] += d["conn_gate"]
    print("\n## B. PKG2 server games: ring-having titanium harvesters (ni27 instances), M1' gate (truth connection at the gate round)\n")
    keys = ["inst", "conn_gate", "ever_conn", "complete", "complete_conn_gate", "complete_spike", "complete_spike_conn_gate", "kept_ii_a", "kept_ii_b",
            "open_spike", "open_spike_conn_gate"]
    print("| quantity | " + " | ".join(TEAMS) + " | all |")
    print("|---|" + "---|" * (len(TEAMS) + 1))
    for k in keys:
        print("| %s | %s | %d |" % (k, " | ".join(str(C[t][k]) for t in TEAMS), sum(C[t][k] for t in TEAMS)))
    print("\nbranches of ring-complete spike deaths, kept / dropped by the gate:", {t: {k: v for k, v in C[t].items() if "branch" in k} for t in TEAMS})
    e13 = [d for d in res if d["branch"] == "e13"]
    print("e13 instance(s):", e13)
    # games with >= 1 kept instance, per opponent
    gt = defaultdict(Counter)
    team_of = {g["gid"]: (g["team"], g["map"]) for g in gs}
    for gid, v in games.items():
        t, m = team_of[gid]
        gt[t]["games"] += 1
        gt[t]["non_oresund"] += m != "oresund"
        gt[t]["games_kept"] += v.get("kept", 0) > 0
        gt[t]["games_kept_complete"] += v.get("kept_complete", 0) > 0
        gt[t]["kept_total"] += v.get("kept", 0)
        gt[t]["games_any_ring"] += v.get("inst", 0) > 0
    print("\nper opponent games: ", {t: dict(gt[t]) for t in TEAMS})
    out["B_counts"] = {t: dict(C[t]) for t in TEAMS}
    out["B_gamecounts"] = {t: dict(gt[t]) for t in TEAMS}


def ring_free(T, O, r, core_blk):
    n = 0
    for v in L.ring8(O):
        if not (0 <= v[0] < T.W and 0 <= v[1] < T.H) or v in core_blk:
            continue
        if T.env(*v) in ("wall", "void"):
            continue
        if T.at(v[0], v[1], r) is None:
            n += 1
    return n


def part_c(out):
    gs20, _ = c9.load9()
    gs20 = [g for g in gs20 if g["arm"] == "holdn" and os.path.isfile(g["path"])]
    assert len(gs20) == 35, len(gs20)
    gt = defaultdict(Counter)
    for g in gs20:
        assert not g["holdout"] and g["map"] not in common.SEEN_FORBID
        GF.refuse_holdout(g["path"], g["map"], g["team_id"])
        T = truth.Truth(g["path"])
        us = 0 if g["seat"] == "A" else 1
        cores = core_tiles(g["path"], us)
        blk = set((cx + dx, cy + dy) for (cx, cy) in cores for dx in (-1, 0, 1) for dy in (-1, 0, 1))   # dec_claim mine_step's 4 x 4 block
        rs = reach_series(g["path"], g["seat"])
        last = T.turns - 1
        lo = up = 0
        for (x, y), recs in T.blds.items():
            if T.env(x, y) != "ore_titanium":
                continue
            for r0, rr, kind, team, i in recs:
                if kind != "harvester" or team != us:
                    continue
                if ring_free(T, (x, y), r0, blk) == 0:
                    continue
                if conn(rs, (x, y), r0) or conn(rs, (x, y), r0 + 1):
                    lo += 1
                if any(conn(rs, (x, y), q) for q in range(r0, (rr if rr is not None else last) + 1)):
                    up += 1
        c = gt[g["team"]]
        c["games"] += 1
        c["non_oresund"] += g["map"] != "oresund"
        if g["map"] != "oresund":
            c["games_lo"] += lo > 0
            c["games_up"] += up > 0
            c["harv_lo"] += lo
            c["harv_up"] += up
    print("\n## C. v20 holdn server games (no M1): titanium harvesters with >= 1 empty ring tile at birth, connected at birth/birth+1 (lo) or ever (up); non-oresund\n")
    print("per opponent:", {t: dict(gt[t]) for t in TEAMS})
    out["C"] = {t: dict(gt[t]) for t in TEAMS}


def band(n, x):
    """the smallest b with P(X <= b - 1) <= 0.025 for X ~ Bin(n, x / n), and that tail."""
    p = x / n
    cdf = 0.0
    b = 0
    for k in range(n + 1):
        pk = math.comb(n, k) * p ** k * (1 - p) ** (n - k)
        if cdf + pk > 0.025:
            b = k
            break
        cdf += pk
    return b, cdf, p


def main():
    print("$ FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-m1p-count/m1p_count.py > experiments/2026-11-27-m1p-count/m1p_count.md\n")
    out = {}
    part_a(out)
    part_b(out)
    part_c(out)
    gb = out["B_gamecounts"]
    nb = sum(gb[t]["non_oresund"] for t in TEAMS)
    xb = sum(gb[t]["games_kept"] for t in TEAMS)
    xc = sum(out["C"][t]["games_lo"] for t in TEAMS)
    nc = sum(out["C"][t]["non_oresund"] for t in TEAMS)
    print("\n## D. firing band over the 30 non-oresund games\n")
    for name, x, n in (("B (PKG2 server, gate proxy)", xb, nb), ("C (v20 holdn, lower)", xc, nc)):
        b, tail, p = band(n, x)
        print("- %s: %d / %d games, p = %.3f; band >= %d (P(X <= %d) = %.3f)" % (name, x, n, p, b, b - 1, tail))
        out.setdefault("D", {})[name] = {"x": x, "n": n, "p": p, "band": b, "tail": tail}
    json.dump(out, open(os.path.join(HERE, "m1p_count.json"), "w"), indent=0, default=list)


if __name__ == "__main__":
    main()
