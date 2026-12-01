"""Target tiles against the fixed expansion of each top team: python3 -I targets.py > targets.out
Writes targets.json. Canonical frame: the opponent is replay side A (core A), we are side B; side-B games of the opponent
are mapped through the map symmetry (lib.sym, 0 mismatched tiles on all 12 maps). Every target is also given in absolute
coordinates for both of our seats.

Per game g of the opponent (games completed since lib.SINCE), per tile t (canonical): first round of a harvester /
conveyor / splitter there, and flow200_g(t) = stacks that left t in r<200 (one distribute_resources move = one stack of
10). Three target kinds (model, the constants are the assumptions written in docs/expansion-targets-2026-12-01.md):

  deny    barrier (3 Ti) on an ore tile they harvest. Blocked per game = 10 x flow200_g(h) if their first harvester there
          is at or after our arrival, x alt (1, or 0.5 when a free ore of the same kind is within +2 walking steps of
          their core that they rarely use).
  choke   barrier (3 Ti) on any walkable tile: per frequent harvester h (built in >= 30% of games), the extra walking
          steps D from their core ring to h with the tile blocked (terrain only). Blocked per game = sum over h built in
          g at or after our arrival (and their own building on the tile, if any, at or after our arrival) of
          10 x flow200_g(h) x min(1, D/10) (unreachable: 1).
  spike   spike (20 Ti) on a walkable tile at Chebyshev >= 2 from their core where they build in < 20% of games. Blocked
          per game = 10 x the largest flow200_g among their tiles in its 8 neighbours (one line; adjacent tiles of a line
          carry the same stacks), x the share of r<200 left after our arrival when they built there first.
  value   = mean over games (0 when the tile is not used: this is (economy blocked) x (repeat rate)).
  cost    = structure Ti + our builder rounds to get there (1 Ti per builder round, model).
  arrival = walking maps: a builder that leaves our core ring at r8 (v103's walking raider schedule) + walking steps to an
          orthogonal neighbour + 1 build round. Throw maps: our landing round (sognefjord seat A r27, seat B r36, measured
          in docs/build-v98-others-defence-2026-12-01.md; andoya r45, estimate from throw.raid first r40) + steps from
          the nearest MAPCFG landing tile + 1.
"""
import collections, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import HERE, MAPS, TEAMS, SINCE, THROW, load, sym, bfs, spawn_ring, cheb_core, passable, q, med  # noqa: E402

START_WALK = 8
LAND = {"sognefjord": {"A": (27, [(19, 13), (20, 14), (19, 12), (20, 13), (19, 15), (21, 14), (20, 15), (19, 14)]),
                       "B": (36, [(16, 13), (15, 14), (16, 12), (15, 13), (16, 15), (14, 14), (15, 15), (16, 14)])},
        "andoya": {"A": (45, [(14, 10), (13, 10), (14, 8), (13, 12), (14, 11), (13, 8), (14, 9), (15, 10)]),
                   "B": (45, [(9, 10), (10, 10), (9, 8), (10, 12), (9, 11), (10, 8), (9, 9), (8, 10)])}}
# LAND[map][our seat] = (landing round, landing tiles) — our seat B lands next to core A (the canonical opponent).
COST = {"barrier": 3, "spike": 20}
N8 = [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if (dx, dy) != (0, 0)]
N4 = [(1, 0), (-1, 0), (0, 1), (0, -1)]

games, ext = load()
result = {}
lines = []


def per_game(g, f):
    s = ext[g["gid"]]["sides"][g["side"]]
    tf = (lambda x, y: (x, y)) if g["side"] == "A" else f
    eco, harv, flow, cin, occ = {}, {}, collections.Counter(), collections.Counter(), {}
    for r, kind, x, y, dr, res, _id in s["builds"]:
        t = tf(x, y)
        occ.setdefault(t, r)
        if kind in ("harvester", "conveyor", "splitter"):
            eco.setdefault(t, r)
        if kind == "harvester":
            harv.setdefault(t, (r, res))
    for key, fl in s["flow"].items():
        flow[tf(*map(int, key.split(",")))] = fl[1]
    for key, fl in s["core_in"].items():
        cin[tf(*map(int, key.split(",")))] = fl[1]
    return {"eco": eco, "harv": harv, "flow": flow, "cin": cin, "occ": occ, "us": g["opp_us"]}


for mp in MAPS:
    gs_all = [g for g in games if g["map"] == mp and g["gid"] in ext and (g["done"] or "") >= SINCE]
    if not gs_all:
        continue
    d0 = ext[gs_all[0]["gid"]]
    nm, f, bad = sym(d0)
    rows = d0["rows"]
    W, H = len(rows[0]), len(rows)
    cA, cB = tuple(d0["cores"]["A"]), tuple(d0["cores"]["B"])
    coreA = {(cA[0] + dx, cA[1] + dy) for dx in (0, 1) for dy in (0, 1)}
    ringA = spawn_ring(cA, rows)
    entA = [t for t in ringA if any((t[0] + dx, t[1] + dy) in coreA for dx, dy in N4)]
    D0 = bfs(rows, entA)
    # our arrival (we are side B in the canonical frame)
    if mp in THROW:
        L, tiles = LAND[mp]["B"]
        DU = bfs(rows, tiles); start = L
    else:
        DU = bfs(rows, spawn_ring(cB, rows)); start = START_WALK

    def arrival(t):
        ds = [DU[n] for n in ((t[0] + dx, t[1] + dy) for dx, dy in N4) if n in DU]
        return None if not ds else start + min(ds) + 1

    for tm in TEAMS:
        gs = [g for g in gs_all if g["team"] == tm]
        if len(gs) < 2:
            continue
        P = [per_game(g, f) for g in gs]
        n = len(P)
        harv_rep = collections.Counter(t for p in P for t in p["harv"])
        bld_rep = collections.Counter(t for p in P for t in p["eco"])
        freq_h = [h for h, c in harv_rep.items() if c / n >= .3]
        res_of = {}
        for p in P:
            for t, (r, res) in p["harv"].items():
                res_of[t] = res
        cands = []
        # ---- deny barriers
        for h in harv_rep:
            a = arrival(h)
            if a is None:
                continue
            alt = 1.0
            dh = min((D0[(h[0] + dx, h[1] + dy)] for dx, dy in N4 if (h[0] + dx, h[1] + dy) in D0), default=None)
            if dh is not None:
                for y in range(H):
                    for x in range(W):
                        if rows[y][x] == rows[h[1]][h[0]] and (x, y) != h and harv_rep[(x, y)] / n < .3:
                            dd = min((D0[(x + dx, y + dy)] for dx, dy in N4 if (x + dx, y + dy) in D0), default=None)
                            if dd is not None and dd <= dh + 2:
                                alt = .5
            vals, used, rs = [], 0, []
            for p in P:
                if h in p["harv"]:
                    used += 1; rs.append(p["harv"][h][0])
                    vals.append(10 * p["flow"][h] * alt if p["harv"][h][0] >= a else 0)
                else:
                    vals.append(0)
            v = sum(vals) / n
            if v <= 0:
                continue
            cands.append({"kind": "deny", "struct": "barrier", "tile": h, "arr": a, "value": v, "vals": vals, "used": used,
                          "in_time": sum(1 for p in P if h in p["harv"] and p["harv"][h][0] >= a),
                          "deadline": q(rs, .25), "r_med": med(rs), "res": res_of.get(h), "alt": alt,
                          "cover": [h], "cost": COST["barrier"] + (a - start)})
        # ---- choke barriers
        Dh = {h: bfs(rows, [h]) for h in freq_h}
        base = {}
        for h in freq_h:
            nb = [(h[0] + dx, h[1] + dy) for dx, dy in N4 if (h[0] + dx, h[1] + dy) in D0]
            base[h] = min((D0[x] for x in nb), default=None)
        on_path = set()
        for h in freq_h:
            if base[h] is None:
                continue
            for t, dv in D0.items():
                if t in Dh[h] and dv + Dh[h][t] <= base[h] + 1:
                    on_path.add(t)
        for t in on_path:
            if t in coreA or rows[t[1]][t[0]] in ("2", "4") and harv_rep[t]:
                continue
            a = arrival(t)
            if a is None:
                continue
            Db = bfs(rows, [e for e in entA if e != t], block=[t])
            dl = {}
            for h in freq_h:
                nb = [(h[0] + dx, h[1] + dy) for dx, dy in N4]
                nd = min((Db[x] for x in nb if x in Db), default=None)
                if base[h] is None:
                    continue
                dl[h] = 1.0 if nd is None else min(1.0, max(0, nd - base[h]) / 10)
            if not any(v > 0 for v in dl.values()):
                continue
            vals, rs = [], []
            for p in P:
                if t in p["eco"]:
                    rs.append(p["eco"][t])
                if t in p["occ"] and p["occ"][t] < a:
                    vals.append(0); continue
                v = 0
                for h, fr in dl.items():
                    if fr > 0 and h in p["harv"] and p["harv"][h][0] >= a:
                        v += 10 * p["flow"][h] * fr
                vals.append(v)
            v = sum(vals) / n
            if v <= 0:
                continue
            hs = sorted((h for h in dl if dl[h] > 0), key=lambda h: -dl[h])
            hr = [p["harv"][h][0] for p in P for h in hs if h in p["harv"]]
            cands.append({"kind": "choke", "struct": "barrier", "tile": t, "arr": a, "value": v, "vals": vals,
                          "used": sum(1 for p in P if any(h in p["harv"] for h in hs)),
                          "in_time": sum(1 for x in vals if x > 0), "deadline": q(rs or hr, .25), "r_med": med(rs or hr),
                          "res": None, "detour": {"%d,%d" % h: round(dl[h] * 10, 1) for h in hs},
                          "cover": hs, "cost": COST["barrier"] + (a - start)})
        # ---- spikes
        for y in range(H):
            for x in range(W):
                s = (x, y)
                if not passable(rows, x, y) or cheb_core(x, y, cA) < 2 or bld_rep[s] / n >= .2:
                    continue
                a = arrival(s)
                if a is None or sum(1 for p in P if s in p["occ"] and p["occ"][s] <= a) / n >= .2:
                    continue
                nbr = [(x + dx, y + dy) for dx, dy in N8]
                vals, rs, used = [], [], 0
                for p in P:
                    best = 0; hit = False
                    for t in nbr:
                        if t in p["eco"] and p["flow"][t] > 0:
                            hit = True
                            r0 = p["eco"][t]
                            frac = 1.0 if a <= r0 else max(0.0, (200 - a) / max(1, 200 - r0))
                            best = max(best, 10 * p["flow"][t] * frac)
                            rs.append(r0)
                    used += hit
                    vals.append(best)
                v = sum(vals) / n
                if v <= 0:
                    continue
                cov = sorted({t for p in P for t in nbr if t in p["eco"]}, key=lambda t: -bld_rep[t])
                cands.append({"kind": "spike", "struct": "spike", "tile": s, "arr": a, "value": v, "vals": vals, "used": used,
                              "in_time": sum(1 for p in P if any(t in p["eco"] and p["eco"][t] >= a for t in nbr)),
                              "deadline": q(rs, .25), "r_med": med(rs), "res": None,
                              "cover": cov[:6], "cost": COST["spike"] + (a - start)})
        for c in cands:
            c["score"] = c["value"] / c["cost"]
        cands.sort(key=lambda c: -c["score"])
        pick = []

        def clash(c, p):
            if c["tile"] == p["tile"]:
                return True
            if "spike" in (c["struct"], p["struct"]) and max(abs(c["tile"][0] - p["tile"][0]), abs(c["tile"][1] - p["tile"][1])) <= 1:
                return True
            a_, b_ = set(map(tuple, c["cover"])), set(map(tuple, p["cover"]))
            if c["kind"] == p["kind"] and a_ and len(a_ & b_) >= .5 * min(len(a_), len(b_)):
                return True
            return False
        for c in cands:
            if any(clash(c, p) for p in pick):
                continue
            pick.append(c)
            if len(pick) == 4:
                break
        bar = [c for c in cands if c["struct"] == "barrier" and not any(clash(c, p) for p in pick)]
        if not any(p["struct"] == "barrier" for p in pick) and bar:
            pick.append(bar[0])
        elif len(pick) < 5:
            rest = [c for c in cands if not any(clash(c, p) for p in pick)]
            if rest:
                pick.append(rest[0])
        intake = [10 * sum(p["cin"].values()) for p in P]
        mean_in = sum(intake) / n if n else 0
        for c in pick:
            vu = [v for v, p in zip(c["vals"], P) if p["us"]]
            vo = [v for v, p in zip(c["vals"], P) if not p["us"]]
            c["value_us"] = round(sum(vu) / len(vu), 1) if vu else None
            c["value_oth"] = round(sum(vo) / len(vo), 1) if vo else None
            c["share"] = round(c["value"] / mean_in, 3) if mean_in else None
        # entrance / order summary
        order = sorted(((med([p["harv"][h][0] for p in P if h in p["harv"]]), h) for h in freq_h))
        ent = collections.Counter()
        for p in P:
            for t, v in p["cin"].items():
                if v > 0:
                    ent[t] += 1
        out = []
        for c in pick:
            t = c["tile"]
            ta = f(*t)
            out.append({"kind": c["kind"], "struct": c["struct"], "deadline": c["deadline"], "r_med": c["r_med"],
                        "arrival": c["arr"], "value_ti": round(c["value"], 1), "value_vs_us": c["value_us"], "value_vs_others": c["value_oth"], "share_of_intake200": c["share"], "cost": c["cost"], "score": round(c["score"], 2),
                        "evidence": "%d/%d" % (c["used"], n), "in_time": "%d/%d" % (c["in_time"], n), "res": c["res"],
                        "detour": c.get("detour"), "alt": c.get("alt"),
                        "seats": {"B": {"our_core": list(cB), "tile": list(t), "cover": [list(x) for x in c["cover"]]},
                                  "A": {"our_core": list(cA), "tile": list(ta), "cover": [list(f(*x)) for x in c["cover"]]}}})
        result["%s|%s" % (mp, tm)] = {
            "map": mp, "team": tm, "n": n, "intake200_ti": round(mean_in, 1), "n_vs_us": sum(g["opp_us"] for g in gs), "won": sum(g["won"] for g in gs),
            "won_vs_us": sum(g["won"] for g in gs if g["opp_us"]),
            "sym": nm, "opp_core_canonical": list(cA), "our_core_canonical": list(cB),
            "order": [{"tile": list(h), "res": res_of.get(h), "r_med": r, "rep": round(harv_rep[h] / n, 2)} for r, h in order],
            "entrances": [{"tile": list(t), "rep": round(c / n, 2)} for t, c in ent.most_common(4)],
            "targets": out}
        lines.append("== %s %s n %d (vs us %d, won %d, intake r<200 %.0f)  order %s  entrances %s" % (
            mp, tm, n, sum(g["opp_us"] for g in gs), sum(g["won"] for g in gs), mean_in,
            " ".join("%s(%d,%d)r%s/%.0f%%" % ((res_of.get(h) or "?")[0], h[0], h[1], r, 100 * harv_rep[h] / n) for r, h in order[:8]),
            " ".join("(%d,%d)%.0f%%" % (t[0], t[1], 100 * c / n) for t, c in ent.most_common(3))))
        for o in out:
            b = o["seats"]["B"]; a_ = o["seats"]["A"]
            lines.append("   %-5s %-7s tile B%s A%s dl %s arr %s value %.0f (us %s oth %s, %.0f%% of intake) cost %d score %.2f ev %s in_time %s %s" % (
                o["kind"], o["struct"], tuple(b["tile"]), tuple(a_["tile"]), o["deadline"], o["arrival"], o["value_ti"],
                o["value_vs_us"], o["value_vs_others"], 100 * (o["share_of_intake200"] or 0), o["cost"],
                o["score"], o["evidence"], o["in_time"],
                ("detour " + str(o["detour"])) if o["detour"] else ("cover " + " ".join("(%d,%d)" % tuple(x) for x in b["cover"][:4]))))
json.dump({"note": __doc__, "since": SINCE, "cells": result}, open(os.path.join(HERE, "targets.json"), "w"), indent=1)
print("\n".join(lines))
