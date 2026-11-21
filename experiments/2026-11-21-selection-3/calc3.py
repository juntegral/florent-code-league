#!/usr/bin/env python3
"""Counts for docs/selection-argument-3.md (third selection argument, design of bots/v12), written before any v12 code or
game. Games: games_v11.games() (v11 = server version 10: 42 band candidate games; v10 = 9 and v4d = 5: band baselines
against the same opponent submissions) and the six Big O dissect games (dissect_games.py, tag "v11d"). All of them were
read for earlier verdicts: here they are selection material and baselines, never an evaluation of v12. Every replay goes
through rr.open_game (holdout checks); sealed maps are dropped by the game lists and refused again here.

  python3 -I experiments/2026-11-21-selection-3/calc3.py > experiments/2026-11-21-selection-3/calc3.txt

Definitions (fixed here before the first run; "home" = Chebyshev <= 8 from our 2x2 core block; ring = the 12 tiles at
Chebyshev 1 from the block; combat maps = every map but oresund):
 T1  per opponent x version: games, wins; games that ever reached v_conn, stock60, GO, stock140, PLACE (rr.milestones);
     "volt cut": our connected voltium harvesters (conn_v) go from >= 1 to 0 for 20 rounds or more before stock140 (the
     definition of experiments/2026-11-21-v11-server/dissect_volt.py); wins among cut / not cut.
 T2  GO without PLACE (decision 3): games with a GO and no PLACE; rounds with phase 1 (GO); whether conn_v was 0 for 20
     rounds or more inside GO while stock < 140 ("starved GO"); the stock when the starve began; our builders lost while
     in GO (remove events of our builder_bots during phase 1); wins.
 T3  the cut (decision 2): for a volt-cut game, the losses of line tiles of ours (conveyor/harvester/splitter removed
     after damage) in [cut - 8, cut], by cause: enemy builder attack on the tile in the 2 rounds before, enemy
     gunner/sentinel/launcher shot on the tile, enemy spike fire from a Chebyshev-1 tile; and whether an enemy building
     stood on that tile within 10 rounds after the loss ("taken").
 T4  home spikes (decision 1): enemy spikes placed at home: games with one, first round (median), count; of them
     touching our ring; enemy barriers placed on our ring tiles (games, first round); our line-tile losses by cause over
     the game; enemy home spikes removed and what hit them in the 4 rounds before (our spike fire from Chebyshev 1, our
     gunner/sentinel shot, our builder attack); enemy heals on their home spikes; our spikes placed at home and how many
     of those were removed; our builders at r100 / r200.
 T5  healed turrets (decision 4): enemy gunners/sentinels/launchers placed at home; our gunner shots on them; shots in a
     round when the target was healed by an enemy builder in that round or the round before; of the enemy home turrets
     removed, what hit them in the 4 rounds before (our gunner, our spike, our builder); enemy heals on their home turrets.
 T6  siege (decision 5): enemy sentinels placed within r^2 <= 32 of a core tile of ours; games with >= 4 of them within
     10 rounds; our phase and stock at the first; rounds from the first to the end.
 T7  ore denial (decision 6): enemy buildings placed before r40 on an ore tile within home (by kind), per opponent."""
import collections
import multiprocessing as mp
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-21-v11-server"))
import games_v11  # noqa: E402
import dissect_games  # noqa: E402
import rr  # noqa: E402

SEALED = {"sognefjord", "aland", "andoya", "gotland", "varanger"}
LINE = ("conveyor", "harvester", "splitter")
TUR = ("gunner", "sentinel", "launcher")
ECO = "oresund"


def cheb_block(p, c):
    return max(max(c[0] - p[0], 0, p[0] - (c[0] + 1)), max(c[1] - p[1], 0, p[1] - (c[1] + 1)))


def r2_block(p, c):
    return min((p[0] - x) ** 2 + (p[1] - y) ** 2 for x in (c[0], c[0] + 1) for y in (c[1], c[1] + 1))


def med(v):
    v = [x for x in v if x is not None]
    return statistics.median(v) if v else None


def one(g):
    if g["map"] in SEALED:
        raise SystemExit("sealed map")
    path = rr.open_game(g)
    s = rr.cached_series(g)
    ms = rr.milestones(s)
    R = s["rows"]
    us = g["us"]
    them = "B" if us == "A" else "A"
    core = tuple(s["cores"][us])
    o = {"gid": g["gid"], "tag": g["tag"], "opp": g["opponent"], "map": g["map"], "won": g["won"], "ms": ms,
         "wc": s["win_condition"]}
    cv = [x["us"]["conn_v"] for x in R]
    first = next((i for i, v in enumerate(cv) if v >= 1), None)
    cut = None
    if first is not None:
        for i in range(first, len(cv) - 20):
            if all(v == 0 for v in cv[i:i + 20]):
                cut = i
                break
    o["cut"] = cut if (cut is not None and (ms["stock140"] is None or cut < ms["stock140"])) else None
    # T2
    go_r = [x["r"] for x in R if x["phase"] == 1]
    o["go_rounds"] = len(go_r)
    starve = None
    for i in go_r:
        if i + 20 <= len(cv) and all(v == 0 for v in cv[i:i + 20]) and R[i]["stock"] < 140:
            starve = i
            break
    o["starve"] = starve
    o["starve_stock"] = R[starve]["stock"] if starve is not None else None
    o["b100"] = R[100]["us"]["builders"] if len(R) > 100 else None
    o["b200"] = R[200]["us"]["builders"] if len(R) > 200 else None
    o["ti200"] = R[200]["us"]["ti"] if len(R) > 200 else None
    D = rr.decode.decode(path, with_entities=True)
    H = D["header"]
    ore = set((x, y) for y, row in enumerate(H["rows"]) for x, c in enumerate(row) if c in ("2", "4"))
    ev_by = collections.defaultdict(list)
    for e in D["events"]:
        ev_by[e[0]].append(e)
    N = len(R)
    tile = {}
    dmg_prev = set()
    losses = []          # (r, x, y, kind, causes)
    eplace = collections.defaultdict(list)   # tile -> rounds an enemy building was placed
    hs = {"n": 0, "first": None, "ring": 0, "removed": collections.Counter(), "heals": 0}
    bar = {"n": 0, "first": None}
    ours = {"spk": 0, "spk_removed": 0}
    tur = {"n": 0, "first": None, "shots": 0, "shots_healed": 0, "removed": collections.Counter(), "heals": 0,
           "shots_spike": 0}
    sen = []
    orep = collections.Counter()
    go_deaths = 0
    home_spikes = {}
    home_turs = {}
    my_spikes = set()
    healed_at = collections.defaultdict(int)     # tile -> last round healed by them
    for r in range(N):
        evs = ev_by.get(r, [])
        dmg = set(e[2] for e in evs if e[1] == "damage")
        for e in evs:
            k = e[1]
            if k == "heal" and e[3] == them:
                b = tile.get((e[6], e[7]))
                if b and b[2] == them:
                    healed_at[(e[6], e[7])] = r
                    if b[0] in home_spikes:
                        hs["heals"] += 1
                    if b[0] in home_turs:
                        tur["heals"] += 1
        for e in evs:
            k = e[1]
            if k == "place":
                _, _, bid, t, kind, x, y, h = e
                if kind in ("builder_bot", "core"):
                    continue
                d = cheb_block((x, y), core)
                if t == them:
                    eplace[(x, y)].append(r)
                    if kind == "spike" and d <= 8:
                        hs["n"] += 1
                        hs["first"] = r if hs["first"] is None else hs["first"]
                        home_spikes[bid] = (x, y)
                        if d <= 2:      # its 8 neighbours include a ring tile
                            hs["ring"] += 1
                    if kind == "barrier" and d == 1:
                        bar["n"] += 1
                        bar["first"] = r if bar["first"] is None else bar["first"]
                    if kind in TUR and d <= 8:
                        tur["n"] += 1
                        tur["first"] = r if tur["first"] is None else tur["first"]
                        home_turs[bid] = (x, y, kind)
                    if kind == "sentinel" and r2_block((x, y), core) <= 32:
                        sen.append(r)
                    if r < 40 and (x, y) in ore and d <= 8:
                        orep[kind] += 1
                elif kind == "spike" and d <= 8:
                    ours["spk"] += 1
                    my_spikes.add(bid)
                tile[(x, y)] = (bid, kind, t)
            elif k == "fire" and e[2] == us and e[3] == "gunner":
                b = tile.get((e[6], e[7]))
                if b and b[2] == them and b[0] in home_turs:
                    tur["shots"] += 1
                    if healed_at.get((e[6], e[7]), -9) >= r - 1:
                        tur["shots_healed"] += 1
                if b and b[2] == them and b[0] in home_spikes:
                    tur["shots_spike"] += 1
            elif k == "remove":
                _, _, bid, t, kind, x, y = e
                if tile.get((x, y), (None,))[0] == bid:
                    del tile[(x, y)]
                if kind == "builder_bot" and t == us and R[r]["phase"] == 1:
                    go_deaths += 1
                if t == us and bid in my_spikes:
                    ours["spk_removed"] += 1
                if t == us and kind in LINE and (bid in dmg or bid in dmg_prev):
                    cause = set()
                    for q in (r - 1, r):
                        for e2 in ev_by.get(q, []):
                            if e2[1] == "attack" and e2[3] == them and (e2[6], e2[7]) == (x, y):
                                cause.add("builder")
                            if e2[1] == "fire" and e2[2] == them:
                                if e2[3] == "spike" and max(abs(e2[4] - x), abs(e2[5] - y)) <= 1:
                                    cause.add("spike")
                                elif (e2[6], e2[7]) == (x, y):
                                    cause.add("turret")
                    losses.append((r, x, y, kind, sorted(cause) or ["?"]))
                if t == them and (bid in home_spikes or bid in home_turs):
                    cause = set()
                    for q in range(r - 4, r + 1):
                        for e2 in ev_by.get(q, []):
                            if e2[1] == "attack" and e2[3] == us and (e2[6], e2[7]) == (x, y):
                                cause.add("builder")
                            if e2[1] == "fire" and e2[2] == us:
                                if e2[3] == "spike" and max(abs(e2[4] - x), abs(e2[5] - y)) <= 1:
                                    cause.add("spike")
                                elif (e2[6], e2[7]) == (x, y):
                                    cause.add(e2[3])
                    key = "+".join(sorted(cause)) or "none seen"
                    (hs if bid in home_spikes else tur)["removed"][key] += 1
        dmg_prev = dmg
    o["losses"] = collections.Counter(c for l in losses for c in l[4])
    o["nloss"] = len(losses)
    cl = []
    if o["cut"] is not None:
        for (r, x, y, kind, cause) in losses:
            if o["cut"] - 8 <= r <= o["cut"]:
                taken = any(r < q <= r + 10 for q in eplace.get((x, y), []))
                cl.append((r, x, y, kind, cause, taken))
    o["cut_losses"] = cl
    o["hs"] = {"n": hs["n"], "first": hs["first"], "ring": hs["ring"], "removed": dict(hs["removed"]), "heals": hs["heals"]}
    o["bar"] = bar
    o["ours"] = ours
    o["tur"] = {k: (dict(v) if isinstance(v, collections.Counter) else v) for k, v in tur.items()}
    o["sen"] = sen
    o["sen4"] = any(sum(1 for q in sen if a <= q <= a + 10) >= 4 for a in sen)
    o["sen_phase"] = R[sen[0]]["phase"] if sen else None
    o["sen_stock"] = R[sen[0]]["stock"] if sen else None
    o["end"] = N - 1
    o["ore"] = dict(orep)
    o["go_deaths"] = go_deaths
    return o


def main():
    G = [dict(g, tag=games_v11.NAME[g["version"]]) for g in games_v11.games()]
    G += [dict(g, tag="v11d") for g in dissect_games.games()]
    with mp.Pool(4) as p:
        O = p.map(one, G)
    print("games %d %s, refused 0 (rr.open_game raised nothing)" % (len(O), dict(collections.Counter(o["tag"] for o in O))))
    C = [o for o in O if o["map"] != ECO]
    opps = sorted(set(o["opp"] for o in C))
    tags = ("v11", "v11d", "v10", "v4d")

    def grp():
        for op in opps:
            for t in tags:
                S = [o for o in C if o["opp"] == op and o["tag"] == t]
                if S:
                    yield op, t, S

    print("\n== T1 plan steps and the voltium cut before stock 140 (combat maps)")
    print("%-22s %-4s  n  W | v_conn s60  GO  s140 PLACE | cut: n W | no cut: n W" % ("opponent", "ver"))
    for op, t, S in grp():
        f = lambda k: sum(1 for o in S if o["ms"][k] is not None)
        cu = [o for o in S if o["cut"] is not None]
        nc = [o for o in S if o["cut"] is None]
        print("%-22s %-4s %2d %2d | %5d %3d %3d %4d %5d | %6d %d | %9d %d" % (
            op[:22], t, len(S), sum(o["won"] for o in S), f("v_conn"), f("stock60"), f("go"), f("stock140"), f("place"),
            len(cu), sum(o["won"] for o in cu), len(nc), sum(o["won"] for o in nc)))
    for t in tags:
        S = [o for o in C if o["tag"] == t]
        cu = [o for o in S if o["cut"] is not None]
        nc = [o for o in S if o["cut"] is None]
        nv = [o for o in S if o["ms"]["v_conn"] is None]
        print("ALL %-4s n %3d W %3d | cut %3d W %2d | no cut %3d W %3d | never a voltium harvester connected %3d W %d | cut round median %s" % (
            t, len(S), sum(o["won"] for o in S), len(cu), sum(o["won"] for o in cu), len(nc), sum(o["won"] for o in nc),
            len(nv), sum(o["won"] for o in nv), med([o["cut"] for o in cu])))

    print("\n== T2 GO without PLACE (decision 3)")
    for op, t, S in grp():
        X = [o for o in S if o["ms"]["go"] is not None and o["ms"]["place"] is None]
        if not X:
            continue
        st = [o for o in X if o["starve"] is not None]
        print("%-22s %-4s GO games %2d | GO-no-PLACE %2d W %d, GO rounds median %s max %s | starved GO %2d (stock at starve %s), builders lost in GO %s" % (
            op[:22], t, sum(1 for o in S if o["ms"]["go"] is not None), len(X), sum(o["won"] for o in X),
            med([o["go_rounds"] for o in X]), max(o["go_rounds"] for o in X), len(st),
            sorted(o["starve_stock"] for o in st), sorted(o["go_deaths"] for o in X)))
    for t in tags:
        S = [o for o in C if o["tag"] == t]
        X = [o for o in S if o["ms"]["go"] is not None and o["ms"]["place"] is None]
        st = [o for o in X if o["starve"] is not None]
        P = [o for o in S if o["ms"]["place"] is not None]
        stp = [o for o in P if o["starve"] is not None]
        print("ALL %-4s GO %3d | GO-no-PLACE %3d W %d (GO rounds median %s) | of them starved %3d W %d, GO rounds median %s | PLACE games %3d W %3d, of them with a starved stretch in GO %d W %d" % (
            t, sum(1 for o in S if o["ms"]["go"] is not None), len(X), sum(o["won"] for o in X), med([o["go_rounds"] for o in X]),
            len(st), sum(o["won"] for o in st), med([o["go_rounds"] for o in st]), len(P), sum(o["won"] for o in P),
            len(stp), sum(o["won"] for o in stp)))

    print("\n== T3 what cut the voltium line (losses of our line tiles in [cut-8, cut], volt-cut games)")
    for op, t, S in grp():
        cu = [o for o in S if o["cut"] is not None]
        if not cu:
            continue
        cc = collections.Counter()
        tk = 0
        nl = 0
        none = 0
        for o in cu:
            if not o["cut_losses"]:
                none += 1
            for l in o["cut_losses"]:
                nl += 1
                tk += 1 if l[5] else 0
                for c in l[4]:
                    cc[c] += 1
        print("%-22s %-4s cut games %2d, cut round median %s | line losses in the window %3d by %s, tile taken by an enemy building within 10 rounds %d | games with no loss in the window %d" % (
            op[:22], t, len(cu), med([o["cut"] for o in cu]), nl, dict(cc), tk, none))

    print("\n== T4 home spikes and the ring (decision 1)")
    for op, t, S in grp():
        hsg = [o for o in S if o["hs"]["n"]]
        bg = [o for o in S if o["bar"]["n"]]
        rem = collections.Counter()
        for o in S:
            rem.update(o["hs"]["removed"])
        ls = collections.Counter()
        for o in S:
            ls.update(o["losses"])
        print("%-22s %-4s n %2d W %2d | home-spike games %2d first r median %s, spikes/game median %s, touching ring total %d | ring-barrier games %2d first r median %s | our line losses by %s | enemy home spikes removed %s, enemy heals on them %d | our home spikes %d removed %d | builders r100 median %s r200 median %s, Ti r200 median %s" % (
            op[:22], t, len(S), sum(o["won"] for o in S), len(hsg), med([o["hs"]["first"] for o in hsg]),
            med([o["hs"]["n"] for o in hsg]), sum(o["hs"]["ring"] for o in S), len(bg), med([o["bar"]["first"] for o in bg]),
            dict(ls), dict(rem), sum(o["hs"]["heals"] for o in S), sum(o["ours"]["spk"] for o in S),
            sum(o["ours"]["spk_removed"] for o in S), med([o["b100"] for o in S]), med([o["b200"] for o in S]),
            med([o["ti200"] for o in S])))
    print("  per game, v11 (Pantheon, Flotte, 5m):")
    for o in C:
        if o["tag"] == "v11" and o["opp"] in ("Pantheon", "The Flotte Experience", "5m"):
            m = o["ms"]
            print("   %-9s %-8s %s end r%-4d %-18s | home spikes %2d first r%s ring %2d, ring barriers %d first r%s | losses %s | v_conn %s s60 %s GO %s s140 %s PLACE %s | builders r100 %s r200 %s Ti r200 %s | our home spikes %d" % (
                o["opp"][:9], o["map"], "W" if o["won"] else "L", o["end"], o["wc"], o["hs"]["n"], o["hs"]["first"], o["hs"]["ring"],
                o["bar"]["n"], o["bar"]["first"], dict(o["losses"]), m["v_conn"], m["stock60"], m["go"], m["stock140"], m["place"],
                o["b100"], o["b200"], o["ti200"], o["ours"]["spk"]))

    print("\n== T5 enemy turrets at home and our gunner shots (decision 4)")
    for op, t, S in grp():
        tg = [o for o in S if o["tur"]["n"]]
        if not tg:
            continue
        rem = collections.Counter()
        for o in S:
            rem.update(o["tur"]["removed"])
        sh = sum(o["tur"]["shots"] for o in S)
        shh = sum(o["tur"]["shots_healed"] for o in S)
        print("%-22s %-4s n %2d | games with an enemy gunner/sentinel/launcher at home %2d W %d (first r median %s, placed %d) | our gunner shots on them %4d, of them on a target healed that round or the one before %4d | enemy heals on them %4d | removed %s | our gunner shots on enemy home spikes %d" % (
            op[:22], t, len(S), len(tg), sum(o["won"] for o in tg), med([o["tur"]["first"] for o in tg]),
            sum(o["tur"]["n"] for o in S), sh, shh, sum(o["tur"]["heals"] for o in S), dict(rem),
            sum(o["tur"]["shots_spike"] for o in S)))
    for t in tags:
        S = [o for o in C if o["tag"] == t]
        tg = [o for o in S if o["tur"]["n"]]
        hg = [o for o in tg if o["tur"]["heals"]]
        sh = sum(o["tur"]["shots"] for o in S)
        shh = sum(o["tur"]["shots_healed"] for o in S)
        print("ALL %-4s games with enemy home turrets %3d W %3d | of them with enemy heals on those turrets %3d W %3d | our gunner shots %5d, on a healed target %5d" % (
            t, len(tg), sum(o["won"] for o in tg), len(hg), sum(o["won"] for o in hg), sh, shh))

    print("\n== T6 sentinel siege (decision 5): >= 4 enemy sentinels within r^2 32 of our core in 10 rounds")
    for op, t, S in grp():
        sg = [o for o in S if o["sen4"]]
        if not sg:
            continue
        print("%-22s %-4s n %2d | siege games %2d W %d | first sentinel r %s | our phase then %s | stock then %s | rounds first->end %s" % (
            op[:22], t, len(S), len(sg), sum(o["won"] for o in sg), [o["sen"][0] for o in sg], [o["sen_phase"] for o in sg],
            [o["sen_stock"] for o in sg], [o["end"] - o["sen"][0] for o in sg]))

    print("\n== T7 enemy buildings placed before r40 on ore tiles at our home (decision 6)")
    for op, t, S in grp():
        og = [o for o in S if o["ore"]]
        if not og:
            continue
        cc = collections.Counter()
        for o in og:
            cc.update(o["ore"])
        print("%-22s %-4s n %2d | games %2d W %d (maps %s) | kinds %s" % (
            op[:22], t, len(S), len(og), sum(o["won"] for o in og), sorted(collections.Counter(o["map"] for o in og).items()), dict(cc)))


if __name__ == "__main__":
    main()
