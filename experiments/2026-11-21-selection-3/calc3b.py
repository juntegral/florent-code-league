#!/usr/bin/env python3
"""Second count for docs/selection-argument-3.md (same games and rules as calc3.py; written before any v12 code or game).

  python3 -I experiments/2026-11-21-selection-3/calc3b.py > experiments/2026-11-21-selection-3/calc3b.txt

Definitions (fixed before the first run; home = Chebyshev <= 8 from our core block; combat maps only):
 U1  core kills: for every loss by core_destroyed, the damage our core took by source (enemy sentinel / gunner shots on a
     core tile x their damage 18 / 7, doc:1090, doc:1080; enemy builder attacks on a core tile x 2, R-ATK-03), the first
     round of core damage, our phase and stock then, the rounds from then to the end.
 U2  feeding spikes: our line buildings (conveyor/harvester/splitter) placed on a tile with a live enemy spike among its 8
     neighbours ("placed in reach"), how many of those were later removed after damage with an enemy spike strike from a
     Chebyshev-1 tile in the 2 rounds before ("died to a spike"), and their base cost (conveyor 3, splitter 6, harvester
     20: doc:1376; the scale is not applied, so the titanium is a lower bound).
 U3  enemy home spikes: placed; ever healed by an enemy builder; lifetime (rounds to removal or to the end); our spikes
     placed within Chebyshev 1 of a live enemy spike ("duel-like": the anti-turret path of defend.py never does this on
     purpose, linedef.duel is off in v11/v10/v4d) and how they ended.
 U4  ammo spent before the salvo: our gunner shots (any target) fired before the first stock >= 140 (or in the whole game
     when stock 140 was never reached), in voltium (4 ammo = 2 voltium a shot, doc:1070); games that never reached stock
     140 but whose peak of (stock + 2 x shots so far) is >= 140 ("the gunner spend alone covers the gap"), and wins;
     the same for stock 60 (never reached, peak of stock + spend >= 60).
 U5  the starved GO and home: for GO-without-PLACE games with a starved stretch (calc3.py T2), our builders at home
     (alive minus squad mask bits from the store) is not read here; printed instead: rounds from the starve to the end or
     to phase 0, and our connected voltium harvesters ever returning (conn_v >= 1 again while still in GO)."""
import collections
import multiprocessing as mp
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import calc3  # noqa: E402
from calc3 import cheb_block, med, rr, games_v11, dissect_games  # noqa: E402

LINE = ("conveyor", "harvester", "splitter")
BASE = {"conveyor": 3, "splitter": 6, "harvester": 20}


def one(g):
    if g["map"] in calc3.SEALED:
        raise SystemExit("sealed map")
    path = rr.open_game(g)
    s = rr.cached_series(g)
    ms = rr.milestones(s)
    R = s["rows"]
    N = len(R)
    us = g["us"]
    them = "B" if us == "A" else "A"
    core = tuple(s["cores"][us])
    ctiles = set((core[0] + a, core[1] + b) for a in (0, 1) for b in (0, 1))
    D = rr.decode.decode(path, with_entities=True)
    ev_by = collections.defaultdict(list)
    for e in D["events"]:
        ev_by[e[0]].append(e)
    o = {"gid": g["gid"], "tag": g["tag"], "opp": g["opponent"], "map": g["map"], "won": g["won"], "ms": ms,
         "wc": s["win_condition"], "end": N - 1}
    cd = collections.Counter()
    cfirst = None
    espk = {}            # id -> [x, y, born, died, healed]
    tile = {}
    placed_reach = {}    # id -> kind
    fed = collections.Counter()
    fed_ti = 0
    nplace = 0
    duel = []            # [born, died, cause]
    myspk = {}
    shots = [0] * N
    dmg_prev = set()
    for r in range(N):
        evs = ev_by.get(r, [])
        dmg = set(e[2] for e in evs if e[1] == "damage")
        for e in evs:
            k = e[1]
            if k == "fire":
                if e[2] == them and (e[6], e[7]) in ctiles and e[3] in ("sentinel", "gunner"):
                    cd[e[3]] += 18 if e[3] == "sentinel" else 7
                    cfirst = r if cfirst is None else cfirst
                if e[2] == us and e[3] == "gunner":
                    shots[r] += 1
            elif k == "attack" and e[3] == them and (e[6], e[7]) in ctiles:
                cd["builder"] += 2
                cfirst = r if cfirst is None else cfirst
            elif k == "heal" and e[3] == them:
                b = tile.get((e[6], e[7]))
                if b and b[0] in espk:
                    espk[b[0]][4] += 1
            elif k == "place":
                _, _, bid, t, kind, x, y, h = e
                if kind in ("builder_bot", "core"):
                    continue
                live = [v for v in espk.values() if v[3] is None and max(abs(v[0] - x), abs(v[1] - y)) <= 1]
                if t == them and kind == "spike" and cheb_block((x, y), core) <= 8:
                    espk[bid] = [x, y, r, None, 0]
                if t == us and kind in LINE:
                    nplace += 1
                    if live:
                        placed_reach[bid] = kind
                if t == us and kind == "spike" and live:
                    myspk[bid] = [r, None, None]
                tile[(x, y)] = (bid, kind, t)
            elif k == "remove":
                _, _, bid, t, kind, x, y = e
                if tile.get((x, y), (None,))[0] == bid:
                    del tile[(x, y)]
                if bid in espk:
                    espk[bid][3] = r
                if bid in myspk:
                    myspk[bid][1] = r
                if bid in placed_reach and (bid in dmg or bid in dmg_prev):
                    sp = any(e2[1] == "fire" and e2[2] == them and e2[3] == "spike" and max(abs(e2[4] - x), abs(e2[5] - y)) <= 1
                             for q in (r - 1, r) for e2 in ev_by.get(q, []))
                    if sp:
                        fed[kind] += 1
                        fed_ti += BASE[kind]
        dmg_prev = dmg
    o["core_dmg"] = dict(cd)
    o["core_first"] = cfirst
    o["core_phase"] = R[cfirst]["phase"] if cfirst is not None else None
    o["core_stock"] = R[cfirst]["stock"] if cfirst is not None else None
    o["nplace"] = nplace
    o["in_reach"] = len(placed_reach)
    o["fed"] = sum(fed.values())
    o["fed_ti"] = fed_ti
    o["espk"] = [(v[2], (v[3] if v[3] is not None else N - 1) - v[2], v[4], v[3] is not None) for v in espk.values()]
    o["myduel"] = [(v[0], None if v[1] is None else v[1] - v[0]) for v in myspk.values()]
    cum = 0
    peak140 = 0
    peak60 = 0
    spend = 0
    for r in range(N):
        cum += shots[r]
        if ms["stock140"] is None or r < ms["stock140"]:
            spend = cum
            peak140 = max(peak140, R[r]["stock"] + 2 * cum)
        if ms["stock60"] is None or r < ms["stock60"]:
            peak60 = max(peak60, R[r]["stock"] + 2 * cum)
    o["spend_volt"] = 2 * spend
    o["peak140"] = peak140
    o["peak60"] = peak60
    go_r = [x["r"] for x in R if x["phase"] == 1]
    cv = [x["us"]["conn_v"] for x in R]
    starve = None
    for i in go_r:
        if i + 20 <= len(cv) and all(v == 0 for v in cv[i:i + 20]) and R[i]["stock"] < 140:
            starve = i
            break
    o["starve"] = starve
    if starve is not None:
        j = starve
        while j < N and R[j]["phase"] == 1:
            j += 1
        o["starve_len"] = j - starve
        o["starve_back"] = any(cv[q] >= 1 for q in range(starve, j))
        o["starve_place"] = ms["place"] is not None and ms["place"] >= starve
    return o


def main():
    G = [dict(g, tag=games_v11.NAME[g["version"]]) for g in games_v11.games()]
    G += [dict(g, tag="v11d") for g in dissect_games.games()]
    G = [g for g in G if g["map"] != calc3.ECO]
    with mp.Pool(4) as p:
        O = p.map(one, G)
    print("combat games %d %s" % (len(O), dict(collections.Counter(o["tag"] for o in O))))
    opps = sorted(set(o["opp"] for o in O))
    tags = ("v11", "v11d", "v10", "v4d")

    print("\n== U1 losses by core_destroyed: damage our core took by source")
    for op in opps:
        for t in tags:
            S = [o for o in O if o["opp"] == op and o["tag"] == t and not o["won"] and o["wc"] == "core_destroyed"]
            if not S:
                continue
            tot = collections.Counter()
            for o in S:
                tot.update(o["core_dmg"])
            print("%-22s %-4s core losses %2d | damage by %s | first core damage r median %s, to the end median %s rounds | our phase then %s | stock then median %s" % (
                op[:22], t, len(S), dict(tot), med([o["core_first"] for o in S]), med([o["end"] - o["core_first"] for o in S if o["core_first"] is not None]),
                dict(collections.Counter(o["core_phase"] for o in S)), med([o["core_stock"] for o in S])))
    for o in O:
        if o["tag"] in ("v11", "v11d") and not o["won"] and o["wc"] == "core_destroyed":
            print("   %-4s %-9s %-8s end r%-4d first core damage r%s by %s | phase %s stock %s | s60 %s GO %s s140 %s PLACE %s" % (
                o["tag"], o["opp"][:9], o["map"], o["end"], o["core_first"], o["core_dmg"], o["core_phase"], o["core_stock"],
                o["ms"]["stock60"], o["ms"]["go"], o["ms"]["stock140"], o["ms"]["place"]))

    print("\n== U2 our line buildings placed inside a live enemy spike's reach")
    for op in opps:
        for t in tags:
            S = [o for o in O if o["opp"] == op and o["tag"] == t]
            if not S or not sum(o["in_reach"] for o in S):
                continue
            print("%-22s %-4s n %2d | line placements %5d, in reach %4d (games %2d), died to a spike %4d, base Ti of those %5d | per game in reach max %d" % (
                op[:22], t, len(S), sum(o["nplace"] for o in S), sum(o["in_reach"] for o in S), sum(1 for o in S if o["in_reach"]),
                sum(o["fed"] for o in S), sum(o["fed_ti"] for o in S), max(o["in_reach"] for o in S)))
    for t in tags:
        S = [o for o in O if o["tag"] == t]
        print("ALL %-4s line placements %5d, in reach %4d (games %3d of %3d), died to a spike %4d, base Ti %5d" % (
            t, sum(o["nplace"] for o in S), sum(o["in_reach"] for o in S), sum(1 for o in S if o["in_reach"]), len(S),
            sum(o["fed"] for o in S), sum(o["fed_ti"] for o in S)))

    print("\n== U3 enemy home spikes: attended or not, lifetime; our spikes beside a live enemy spike")
    for op in opps:
        for t in tags:
            S = [o for o in O if o["opp"] == op and o["tag"] == t]
            E = [x for o in S for x in o["espk"]]
            if not E:
                continue
            healed = [x for x in E if x[2] > 0]
            M = [x for o in S for x in o["myduel"]]
            print("%-22s %-4s enemy home spikes %3d | ever healed %3d | removed %3d | lifetime median %s (healed %s, never healed %s) | our spikes placed beside a live enemy spike %2d, removed %2d, their lifetime median %s" % (
                op[:22], t, len(E), len(healed), sum(1 for x in E if x[3]), med([x[1] for x in E]), med([x[1] for x in healed]),
                med([x[1] for x in E if x[2] == 0]), len(M), sum(1 for x in M if x[1] is not None), med([x[1] for x in M])))

    print("\n== U4 gunner ammo spent before the salvo stock (voltium = 2 a shot)")
    for op in opps:
        for t in tags:
            S = [o for o in O if o["opp"] == op and o["tag"] == t]
            if not S:
                continue
            n140 = [o for o in S if o["ms"]["stock140"] is None]
            gap = [o for o in n140 if o["peak140"] >= 140]
            n60 = [o for o in S if o["ms"]["stock60"] is None]
            gap60 = [o for o in n60 if o["peak60"] >= 60]
            print("%-22s %-4s n %2d | voltium spent on gunner shots before stock 140: median %s max %s | never stock 140: %2d (W %d), of them peak(stock + spend) >= 140: %2d | never stock 60: %2d, of them peak(stock + spend) >= 60: %2d" % (
                op[:22], t, len(S), med([o["spend_volt"] for o in S]), max(o["spend_volt"] for o in S), len(n140),
                sum(o["won"] for o in n140), len(gap), len(n60), len(gap60)))
    for t in tags:
        S = [o for o in O if o["tag"] == t]
        n140 = [o for o in S if o["ms"]["stock140"] is None]
        gap = [o for o in n140 if o["peak140"] >= 140]
        n60 = [o for o in S if o["ms"]["stock60"] is None]
        gap60 = [o for o in n60 if o["peak60"] >= 60]
        print("ALL %-4s n %3d | never stock 140: %3d (W %d), of them peak(stock + spend) >= 140: %2d %s | never stock 60: %3d, of them peak >= 60: %2d" % (
            t, len(S), len(n140), sum(o["won"] for o in n140), len(gap),
            sorted(collections.Counter(o["opp"][:9] for o in gap).items()), len(n60), len(gap60)))

    print("\n== U5 the starved GO: how long, did voltium come back, did PLACE follow")
    for t in tags:
        S = [o for o in O if o["tag"] == t and o["starve"] is not None]
        print("ALL %-4s starved-GO games %2d W %d | starve round median %s | rounds starved in GO median %s max %s | voltium connected again while in GO %2d | PLACE after the starve %2d (W %d)" % (
            t, len(S), sum(o["won"] for o in S), med([o["starve"] for o in S]), med([o["starve_len"] for o in S]),
            max([o["starve_len"] for o in S] or [0]), sum(1 for o in S if o["starve_back"]),
            sum(1 for o in S if o["starve_place"]), sum(o["won"] for o in S if o["starve_place"])))


if __name__ == "__main__":
    main()
