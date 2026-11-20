#!/usr/bin/env python3
"""The voltium line of v4d in the weak-four band games: how long it must live, what cut it first, and what denying the
tiles around it would take. Reads games.jsonl (income.py) for the game list and re-decodes each replay (same holdout
check as income.py: rows.jsonl rows only, sealed maps refused by name).

Per game:
  bank rounds: first round voltium_collected >= 60 / 140 / 200; first round stock (ammo // 2 + voltium) >= 140
  the voltium line at round L = (first voltium connection + 12, capped by the first enemy cut - 1 and the game end):
    line tiles = harvester tiles + path tiles of every connected voltium harvester (income.py trace rule)
    ring1 = tiles at Chebyshev 1 of a line tile that are inside the map, not wall (env 1), not our core, not a line tile;
    counted: all, free (no building on it at L), and free ones orthogonally adjacent to a line tile
  first enemy-caused voltium disconnect before voltium_collected >= 200: round, cause, removed kind, and
    - for a spike cause: the adjacent enemy spike's placement round, the tile the placing builder stood on
      (build_action event of that round and target) and that tile's Chebyshev distance to the line,
      whether the spike tile was in ring1
    - for a builder cause: the first enemy attack round on that tile, where the attacker stood (ring1 or not)
  connected voltium harvester-rounds before that cut (one harvester connected for one round = 1; 2.5 voltium each
    by the 10-per-4-rounds rate, docs/florent-docs.md:1219)
  enemy mines placed in the game (count, first round): does this opponent use mines itself?
Usage: python3 -I keep.py [--tables]   -> keep.jsonl + tables on stdout (--tables: only reprint from keep.jsonl)"""
import json
import multiprocessing
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import income  # noqa: E402
decode = income.decode
DV = income.DV
WEAK = ["Pantheon", "Big O", "The Flotte Experience", "Lorem Ipsum"]
ENEMY = ("spike", "turret", "builder", "other", "mine")


def cheb_to(tiles, x, y):
    return min(max(abs(x - a), abs(y - b)) for (a, b) in tiles) if tiles else None


def game(row):
    us = row["seat"]
    th = income.other(us)
    path = os.path.join(income.SCR, "%s_game_%s.replay26" % (row["match_id"], row["game"]))
    D = decode.decode(path, True)
    H = D["header"]
    rows = D["rounds"]
    N = len(rows)
    ev = D["events"]
    life = {l["id"]: l for l in D["lifetimes"]}
    cores = {c["team"]: tuple(c["pos"]) for c in H["cores"]}
    fp = {(cores[us][0] + dx, cores[us][1] + dy) for dx in (0, 1) for dy in (0, 1)}
    W, Hh = len(H["rows"][0]), len(H["rows"])
    me = [rw[us] for rw in rows]

    def first(pred):
        for r in range(N):
            if pred(r):
                return r
        return None
    vc = {k: first(lambda r, k=k: me[r]["voltium_collected"] >= k) for k in (60, 140, 200)}
    stock140 = first(lambda r: me[r]["ammo"] // 2 + me[r]["voltium"] >= 140)
    lim = vc[200] if vc[200] is not None else N
    cut = None
    for d in row["discs"]:
        if d["res"] == "volt" and d["cause"] in ENEMY and d["r"] < lim:
            cut = d
            break
    conn0 = row["volt_conn_first"]
    out = {"match_id": row["match_id"], "game": row["game"], "opponent": row["opponent"], "map": row["map"],
           "seat": us, "won": row["won"], "go": row["go"], "place": row["place"], "N": N, "vc_round": vc,
           "stock140": stock140, "vc_final": me[-1]["voltium_collected"], "conn0": conn0, "cut": cut,
           "core_dist": row["core_dist"]}
    emines = [e[0] for e in ev if e[1] == "place" and e[3] == th and e[4] == "mine"]
    out["enemy_mines"] = len(emines)
    out["enemy_mine_first"] = emines[0] if emines else None
    out["our_mines"] = sum(1 for e in ev if e[1] == "place" and e[3] == us and e[4] == "mine")
    if conn0 is None:
        return out
    L = min(conn0 + 12, N - 1)
    if cut is not None:
        L = min(L, cut["r"] - 1)
    L = max(L, conn0)
    # rebuild the buildings up to L, and count connected voltium harvester-rounds up to the cut
    by_round = {}
    for e in ev:
        if e[1] in ("place", "remove") and e[4] not in ("builder_bot", "core"):
            by_round.setdefault(e[0], []).append(e)
    tiles = {}
    vh = {}
    line_at_L = None
    free_at_L = None
    hr = 0
    end = cut["r"] if cut is not None else lim
    paths = {}

    def trace(h):
        hx, hy = h["x"], h["y"]
        for d in DV.values():
            if (hx + d[0], hy + d[1]) in fp:
                return [(hx, hy)]
        best = None
        for d in DV.values():
            stack = [((hx + d[0], hy + d[1]), (hx, hy), [(hx, hy)])]
            seen = set()
            while stack:
                q, frm, pth = stack.pop()
                if q in seen:
                    continue
                seen.add(q)
                b = tiles.get(q)
                if not b or b["team"] != us or b["kind"] not in ("conveyor", "splitter"):
                    continue
                dv = DV.get(b["dir"])
                if dv is None:
                    continue
                if b["kind"] == "conveyor":
                    if (q[0] + dv[0], q[1] + dv[1]) == frm:
                        continue
                    outs = [dv]
                else:
                    back = (frm[0] - q[0], frm[1] - q[1])
                    outs = [o for o in DV.values() if o != back]
                for o in outs:
                    nx = (q[0] + o[0], q[1] + o[1])
                    if nx in fp:
                        cand = pth + [q]
                        if best is None or len(cand) < len(best):
                            best = cand
                    else:
                        stack.append((nx, q, pth + [q]))
        return best
    for r in range(0, min(N, max(end, L) + 1)):
        evs = by_round.get(r)
        if evs:
            for e in evs:
                if e[1] == "place":
                    tiles[(e[5], e[6])] = life[e[2]]
                    if e[3] == us and e[4] == "harvester" and income_env(H, e[5], e[6]) == "4":
                        vh[e[2]] = {"x": e[5], "y": e[6]}
                else:
                    p = (e[5], e[6])
                    if tiles.get(p) is not None and tiles[p]["id"] == e[2]:
                        del tiles[p]
                    vh.pop(e[2], None)
            paths = {i: trace(h) for i, h in vh.items()}
        if r < end:
            hr += sum(1 for p in paths.values() if p)
        if r == L:
            line = set()
            for p in paths.values():
                if p:
                    line.update(p)
            line_at_L = line
            free_at_L = set()
            ring = set()
            for (x, y) in line:
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        q = (x + dx, y + dy)
                        if q in line or q in fp or not (0 <= q[0] < W and 0 <= q[1] < Hh):
                            continue
                        if income_env(H, q[0], q[1]) == "1":
                            continue
                        ring.add(q)
            free_at_L = set(q for q in ring if q not in tiles)
            orth = set(q for q in free_at_L if any((q[0] + d[0], q[1] + d[1]) in line for d in DV.values()))
            out.update({"L": L, "line_tiles": len(line), "ring1": len(ring), "ring1_free": len(free_at_L),
                        "ring1_free_orth": len(orth)})
    out["harvester_rounds_before_cut"] = hr
    if cut is not None and cut.get("kind") and line_at_L is not None:
        x, y = cut["x"], cut["y"]
        if cut["cause"] == "spike":
            sp = None
            for e in ev:
                if e[1] == "place" and e[3] == th and e[4] == "spike" and e[0] <= cut["r"] \
                        and max(abs(e[5] - x), abs(e[6] - y)) <= 1:
                    l = life[e[2]]
                    if l["died"] is None or l["died"] >= cut["r"] - 1:
                        sp = e
            if sp is not None:
                stand = None
                for e in ev:
                    if e[0] == sp[0] and e[1] == "build_action" and e[3] == th and (e[6], e[7]) == (sp[5], sp[6]):
                        stand = (e[4], e[5])
                out["cut_spike"] = {"placed": sp[0], "lead_to_cut": cut["r"] - sp[0], "after_conn": sp[0] - conn0,
                                    "in_ring1": (sp[5], sp[6]) in (free_at_L or set()),
                                    "spike_cheb_line": cheb_to(line_at_L, sp[5], sp[6]),
                                    "stand_cheb_line": cheb_to(line_at_L, stand[0], stand[1]) if stand else None}
        elif cut["cause"] == "builder":
            att = [e for e in ev if e[1] == "attack" and e[3] == th and (e[6], e[7]) == (x, y) and e[0] <= cut["r"]]
            if att:
                a = att[0]
                out["cut_attack"] = {"first": a[0], "lead_to_cut": cut["r"] - a[0], "after_conn": a[0] - conn0,
                                     "n_attacks": len(att),
                                     "stand_in_ring1": (a[4], a[5]) in (free_at_L or set()),
                                     "stand_cheb_line": cheb_to(line_at_L, a[4], a[5])}
    return out


def income_env(H, x, y):
    try:
        return H["rows"][y][x]
    except IndexError:
        return "?"


def safe(row):
    try:
        return game(row)
    except Exception as e:
        return {"error": "%s: %s" % (type(e).__name__, e), "match_id": row["match_id"], "game": row["game"]}


def rng(xs):
    xs = sorted(x for x in xs if x is not None)
    return "-" if not xs else "%g/%g/%g (n %d)" % (xs[0], statistics.median(xs), xs[-1], len(xs))


def main():
    G = [json.loads(x) for x in open(os.path.join(HERE, "games.jsonl")) if x.strip()]
    G = [g for g in G if "error" not in g and g["map"] not in income.SEALED]
    kp = os.path.join(HERE, "keep.jsonl")
    if "--tables" not in sys.argv:
        with multiprocessing.Pool(2) as pool:
            K = pool.map(safe, G, chunksize=4)
        with open(kp, "w") as fh:
            for k in K:
                fh.write(json.dumps(k, sort_keys=True) + "\n")
    K = [json.loads(x) for x in open(kp) if x.strip()]     # read back: JSON keys are strings
    err = [k for k in K if "error" in k]
    print("games %d errors %d" % (len(K), len(err)))
    for k in err:
        print("  error", k)
    K = [k for k in K if "error" not in k]
    maps = sorted(set(k["map"] for k in K))
    print("\n== K1 per map, weak four: bank milestones and the first enemy cut of the voltium line before 200 banked")
    for m in maps:
        ks = [k for k in K if k["map"] == m and k["opponent"] in WEAK]
        cut = [k for k in ks if k["cut"]]
        print("%-9s n %2d core_dist %s | connected %2d | banked>=60 %2d >=140 %2d >=200 %2d | stock140 %2d | GO %2d PLACE %2d won %2d" % (
            m, len(ks), sorted(set(k["core_dist"] for k in ks)), sum(1 for k in ks if k["conn0"] is not None),
            sum(1 for k in ks if k["vc_round"]["60"] is not None), sum(1 for k in ks if k["vc_round"]["140"] is not None),
            sum(1 for k in ks if k["vc_round"]["200"] is not None), sum(1 for k in ks if k["stock140"] is not None),
            sum(1 for k in ks if k["go"] is not None), sum(1 for k in ks if k["place"] is not None), sum(k["won"] for k in ks)))
        print("          first connection %s | banked 140 at %s | 200 at %s" % (
            rng([k["conn0"] for k in ks]), rng([k["vc_round"]["140"] for k in ks]), rng([k["vc_round"]["200"] for k in ks])))
        print("          enemy cut before 200 banked: %2d games | round %s | rounds after first connection %s | "
              "harvester-rounds before it %s | cause %s" % (
                  len(cut), rng([k["cut"]["r"] for k in cut]), rng([k["cut"]["r"] - k["conn0"] for k in cut]),
                  rng([k["harvester_rounds_before_cut"] for k in cut]),
                  dict((c, sum(1 for k in cut if k["cut"]["cause"] == c)) for c in sorted(set(k["cut"]["cause"] for k in cut)))))
        print("          line tiles %s | ring1 %s | ring1 free %s | of them orthogonal %s" % (
            rng([k.get("line_tiles") for k in ks]), rng([k.get("ring1") for k in ks]), rng([k.get("ring1_free") for k in ks]),
            rng([k.get("ring1_free_orth") for k in ks])))
    print("\n== K2 outcome by 'banked 200 voltium' and by 'enemy cut before 200', all six opponents")
    for name, sel in (("weak four", lambda k: k["opponent"] in WEAK), ("5m + Leviathan", lambda k: k["opponent"] not in WEAK)):
        ks = [k for k in K if sel(k)]
        for lab, f in (("banked>=200", lambda k: k["vc_round"]["200"] is not None),
                       ("banked 140..199", lambda k: k["vc_round"]["140"] is not None and k["vc_round"]["200"] is None),
                       ("banked 60..139", lambda k: k["vc_round"]["60"] is not None and k["vc_round"]["140"] is None),
                       ("banked <60", lambda k: k["vc_round"]["60"] is None)):
            a = [k for k in ks if f(k)]
            print("  %-15s %-16s n %3d GO %3d PLACE %3d won %3d | enemy cut before 200: %3d" % (
                name, lab, len(a), sum(1 for k in a if k["go"] is not None), sum(1 for k in a if k["place"] is not None),
                sum(k["won"] for k in a), sum(1 for k in a if k["cut"])))
    print("\n== K3 the first cut, weak four: the cutting spike / attacker")
    for o in WEAK:
        ks = [k for k in K if k["opponent"] == o]
        sp = [k["cut_spike"] for k in ks if k.get("cut_spike")]
        at = [k["cut_attack"] for k in ks if k.get("cut_attack")]
        print("%-22s cuts %2d | spike found %2d: placed after first connection %s, placement to cut %s, spike on a free ring1 tile %d/%d, "
              "placing builder's distance to the line %s" % (
                  o, sum(1 for k in ks if k["cut"]), len(sp), rng([s["after_conn"] for s in sp]),
                  rng([s["lead_to_cut"] for s in sp]), sum(1 for s in sp if s["in_ring1"]), len(sp),
                  rng([s["stand_cheb_line"] for s in sp])))
        print("%-22s          | builder attack found %2d: first attack after first connection %s, first attack to cut %s, "
              "attacker on a free ring1 tile %d/%d, attacks %s" % (
                  "", len(at), rng([a["after_conn"] for a in at]), rng([a["lead_to_cut"] for a in at]),
                  sum(1 for a in at if a["stand_in_ring1"]), len(at), rng([a["n_attacks"] for a in at])))
    print("\n== K4 mines in these games")
    for o in WEAK + ["5m", "Leviathan"]:
        ks = [k for k in K if k["opponent"] == o]
        print("%-22s games with enemy mines %2d/%2d | enemy mines per such game %s | first %s | our mines laid (all games) %d" % (
            o, sum(1 for k in ks if k["enemy_mines"]), len(ks), rng([k["enemy_mines"] for k in ks if k["enemy_mines"]]),
            rng([k["enemy_mine_first"] for k in ks]), sum(k["our_mines"] for k in ks)))
    print("\n== K5 weak four, per opponent x map: games / connected / banked 140 / enemy cut before 200 / GO / PLACE / won")
    for o in WEAK:
        for m in maps:
            ks = [k for k in K if k["opponent"] == o and k["map"] == m]
            print("  %-22s %-9s %d / %d / %d / %d / %d / %d / %d   cut rounds %s" % (
                o, m, len(ks), sum(1 for k in ks if k["conn0"] is not None),
                sum(1 for k in ks if k["vc_round"]["140"] is not None), sum(1 for k in ks if k["cut"]),
                sum(1 for k in ks if k["go"] is not None), sum(1 for k in ks if k["place"] is not None),
                sum(k["won"] for k in ks), sorted(k["cut"]["r"] for k in ks if k["cut"])))


if __name__ == "__main__":
    main()
