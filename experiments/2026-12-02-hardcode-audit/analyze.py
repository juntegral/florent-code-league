"""Hardcode audit step 3: per hardcoded item (ITEMS below, from bots/v15/mapcfg.py and the race orders of
inventory.json), per server game of a version that carried it: did it fire, what did it do, is the targeted enemy
behaviour still there. Reads the compact game records of extract.py (no replays). Standard library only.
Usage: python3 -I experiments/2026-12-02-hardcode-audit/analyze.py GAMES_DIR INVENTORY.json OUT.json

Definitions (all from the replay; stdout / indicators are stripped on the server, so "fired" is read from the board):
- laid: a building of ours of the item's kind on a listed tile, born inside the item's round window.
- kill: a mine_triggered event on a listed tile whose mine is ours and whose victim is an enemy builder.
- fate of a laid structure: trig (went off), dug (an enemy builder attacked its tile), spiked (an enemy spike stood
  within Chebyshev 1 when it died: spikes hit buildings too), enemy (other damage: turret shots), self (removed with no
  damage: our own destroy), alive (standing at the end); over = a building of ours of another kind later on that tile
  (our own line wanted the tile).
- enemy visit: an enemy builder standing on a listed tile (path from move events, birth tile) inside the window;
  armed = a mine of ours was standing there at that round.
- script: a race order's build ops ('b', r, kind, x, y, dir) up to its cap: on time = our building of that kind on
  that tile born in [r, r + 3]; late = (r + 3, r + 25]; missed otherwise. Move ops: builder k (k-th builder we spawned)
  on the tile at round r.
"""
import collections
import glob
import json
import os
import sys

TOP = ("TF", "Fable Maximus", "Clankers", "O(1)", "Pantheon", "Merch Trader", "Cookie SE")


def opp_group(o):
    return o if o in TOP else "others"


# ----------------------------------------------------------------------------------------------- the items
# kind: mine / spike / barrier / launcher; v0: first server version that carried the item in its current form.
# w: round window (from, to) in which the item may build. target: the opponent / behaviour it was written against.
def T(*xs):
    return [tuple(x) for x in xs]


ITEMS = [
    # aland
    dict(id="aland.A.choke", map="aland", seat="A", param="choke.mines", kind="mine", w=(0, 150), v0=46,
         tiles=T((9, 4), (10, 4), (4, 9), (4, 10)), target="V60 self-play siege spikes (v61); corridors",
         why="v61: aland's two 1-wide corridors 3-6 steps from each core"),
    dict(id="aland.B.choke", map="aland", seat="B", param="choke.mines", kind="mine", w=(0, 150), v0=46,
         tiles=T((22, 27), (21, 27), (27, 22), (27, 21)), target="V60 self-play siege spikes (v61); corridors",
         why="v61: aland corridors, seat B"),
    # dovre
    dict(id="dovre.A.choke", map="dovre", seat="A", param="choke.mines", kind="mine", w=(40, 52), v0=95,
         tiles=T((13, 5)), target="Clankers r0/r3 walker crossing (13,5) r52-56",
         why="v124: Clankers crossing mine"),
    dict(id="dovre.B.land", map="dovre", seat="B", param="land.mines", kind="mine", w=(10, 1000), v0=69,
         tiles=T((24, 29)), target="TF / Merch spike tile beside harvester (25,29)",
         why="v89: corridor-mouth tile; enemy cannot build a spike on a mined tile"),
    # fano
    dict(id="fano.A.chokeS", map="fano", seat="A", param="choke.mines S (gated)", kind="spike", w=(0, 200), v0=76,
         tiles=T((5, 5), (2, 5), (5, 2), (2, 2)), target="enemy builder within r2 18 of core by r15 (v96 ring)",
         why="v96 RGS gated core-corner spikes"),
    dict(id="fano.A.choke", map="fano", seat="A", param="choke.mines", kind="mine", w=(0, 200), v0=49,
         tiles=T((9, 4), (8, 4), (9, 3), (10, 4)), target="TF seat-B sentinel stand tile (9,3) (v64 SPOTS)",
         why="v64: TF's first core-hitting sentinel tile + its neighbours"),
    dict(id="fano.A.chokeL", map="fano", seat="A", param="choke.mines L (gated)", kind="launcher", w=(4, 200), v0=99,
         tiles=T((7, 4)), target="Clankers r0 raider at (8,5)-(9,7) r4-8 (16/16 at v75+)",
         why="v127: snatch launcher beside the early raider's stand"),
    dict(id="fano.A.land", map="fano", seat="A", param="land.mines (trig)", kind="mine", w=(0, 400), v0=66,
         tiles=T((4, 11), (5, 11), (6, 11), (3, 10), (3, 9), (7, 1), (6, 1), (9, 1), (5, 1)),
         target="TF walker past (4,11) r18 after a TF sentinel within r2 36 by r20",
         why="v86 S1F3t: TF rush walk-path mines, armed by a TF sentinel"),
    dict(id="fano.B.land", map="fano", seat="B", param="land.mines", kind="mine", w=(0, 400), v0=53,
         tiles=T((8, 8), (11, 4), (12, 5), (13, 10), (14, 8), (8, 12), (11, 14), (14, 14)),
         target="TF (v40-49) builders' steps (8,8) r7, (11,4) r18 and stand tiles",
         why="v70: TF beat seat B 12/12 with fixed walks"),
    dict(id="fano.B.chokeS", map="fano", seat="B", param="choke.mines S/M (gated)", kind="any", w=(0, 200), v0=76,
         tiles=T((10, 10), (13, 10), (10, 13), (13, 13), (10, 7), (9, 7)),
         target="enemy builder within r2 18 of core by r15", why="v96 RGS gated ring, seat B"),
    dict(id="fano.B.chokeL", map="fano", seat="B", param="choke.mines L (gated)", kind="launcher", w=(10, 200), v0=99,
         tiles=T((11, 6)), target="Clankers / O(1) r0-r3 raider at (10,7) r10-13",
         why="v127: snatch launcher beside (10,7)"),
    # hallands
    dict(id="hallands.A.land", map="hallands", seat="A", param="land.mines", kind="mine", w=(42, 1000), v0=56,
         tiles=T((9, 3), (6, 13), (6, 14), (4, 12), (5, 3)), target="Clankers (9,3) r64, Merch (6,13) r36 stand tiles",
         why="v76: stand / spike tiles beside my first harvesters"),
    dict(id="hallands.B.land", map="hallands", seat="B", param="land.mines", kind="mine", w=(46, 1000), v0=68,
         tiles=T((28, 24), (28, 25), (29, 24), (28, 23), (29, 25), (29, 26), (20, 24), (26, 18), (26, 17), (24, 16),
                 (20, 25)), target="TF siege-sentinel tiles north of core (v88) + Clankers/Merch stand tiles (v76)",
         why="v88 K + v76 htB146"),
    dict(id="hallands.B.ringS", map="hallands", seat="B", param="land.ring (gated)", kind="spike", w=(0, 1000), v0=78,
         tiles=T((27, 27), (30, 27), (27, 30)), target="enemy turret within Cheb 3 / sentinel within 4 of core by r150",
         why="v101: gated core ring"),
    dict(id="hallands.B.ringM", map="hallands", seat="B", param="land.ring (gated) mine", kind="mine", w=(0, 1000), v0=78,
         tiles=T((24, 25)), target="same gate", why="v101 ring mine"),
    # lofoten
    dict(id="lofoten.B.land", map="lofoten", seat="B", param="land.mines", kind="mine", w=(0, 600), v0=53,
         tiles=T((22, 19), (19, 22), (25, 19), (19, 25), (19, 20), (22, 17), (17, 22)),
         target="TF (v40-49) walks into the seat-B corner", why="v70: five ways into my corner + two TF walk tiles"),
    # samso
    dict(id="samso.A.land", map="samso", seat="A", param="land.mines", kind="mine", w=(0, 1000), v0=56,
         tiles=T((8, 11), (9, 4), (10, 4), (11, 4), (7, 6), (5, 8), (6, 5), (8, 1), (7, 1), (9, 1), (8, 0)),
         target="Coreflood (8,11) r30, Clankers (9..11,4) r67-88, TF sentinel (8,1)", why="v76 samso A"),
    dict(id="samso.B.land", map="samso", seat="B", param="land.mines", kind="mine", w=(0, 1000), v0=56,
         tiles=T((17, 17), (18, 13), (18, 14), (18, 21), (18, 20), (19, 20), (24, 18), (20, 17), (22, 15)),
         target="Coreflood (17,17) r36, Clankers (18,13)/(18,14) r36-44", why="v76 samso B"),
    # sognefjord
    dict(id="sognefjord.A.mines", map="sognefjord", seat="A", param="race.alt v140 mines", kind="mine", w=(4, 9),
         v0=104, tiles=T((8, 11), (8, 12)), target="TF r0 hop builder landing (8,12)/(8,11) at r8",
         why="v122/v140 landing mines"),
    dict(id="sognefjord.B.mine", map="sognefjord", seat="B", param="race.alt v122 mine", kind="mine", w=(4, 9),
         v0=102, tiles=T((27, 12)), target="TF r0 hop builder landing (27,12) at r8", why="v122 seat B"),
    dict(id="sognefjord.A.rlau", map="sognefjord", seat="A", param="throw.raid launcher L", kind="launcher",
         w=(0, 1000), v0=77, tiles=T((16, 15)), target="raid launcher tile (v67 thx copy)", why="v67/v98 throw.raid"),
    dict(id="sognefjord.B.rlau", map="sognefjord", seat="B", param="throw.raid launcher L", kind="launcher",
         w=(0, 1000), v0=77, tiles=T((19, 15)), target="raid launcher tile (v67 thx copy)", why="v67/v98 throw.raid"),
    # tjorn
    dict(id="tjorn.A.pocket", map="tjorn", seat="A", param="pocket.spike walk", kind="spike", w=(6, 60), v0=100,
         tiles=T((6, 11), (6, 9)), target="TF sentinel on (7,10) r9 (19/19 at v76+)", why="v134"),
    dict(id="tjorn.B.mine", map="tjorn", seat="B", param="race.alt v123 mine", kind="mine", w=(3, 9), v0=93,
         tiles=T((13, 15)), target="Fable r0 builder thrown onto (13,15) at r4", why="v123"),
    dict(id="tjorn.B.south", map="tjorn", seat="B", param="land.mines (south edge)", kind="mine", w=(0, 500), v0=53,
         tiles=T((14, 17), (12, 17), (19, 17)), target="walking raider spike (14,16) on the (13..17,15) line (RUSHT/CUTT/TFX)",
         why="v70 south-edge mines"),
    dict(id="tjorn.B.east", map="tjorn", seat="B", param="land.mines (x=21 east edge)", kind="mine", w=(0, 500), v0=53,
         tiles=T((21, 5), (21, 3), (21, 7), (20, 8), (19, 8), (21, 10), (21, 12)),
         target="TF (v40-49) walkers down the east edge x=21 from r55", why="v70 TF east-edge route"),
]

# tile-less items checked by a proxy (see each function)
SCRIPTS = [
    # (id, map, seat, v0, target / source)
    ("aland.A.race", "aland", "A", 86, "TF seat A order df0aa6d7 g1 (v115), cap 80, hold 0"),
    ("aland.B.race", "aland", "B", 48, "v62 opening 2bdec660 g3, cap 14"),
    ("hallands.A.race", "hallands", "A", 82, "v111 89cd9dda seat-B point mirror, cap 40"),
    ("hallands.B.race", "hallands", "B", 96, "v125 Fable 9b7bcbfe g1 seat B, to r100"),
    ("lofoten.A.race", "lofoten", "A", 86, "v115 TF df0aa6d7 g5 seat A, to r100"),
    ("sognefjord.A.race", "sognefjord", "A", 104, "v140 = v82 Fable 3118cb40 g5 b1/b2 to r70 + mines"),
    ("sognefjord.B.race", "sognefjord", "B", 102, "v122 = v82 Fable ca6e028a g6 b1/b2 to r70 + mine"),
    ("tjorn.A.race", "tjorn", "A", 93, "v80/v84 558aed11 g3 seat A (Clankers) to r70"),
    ("tjorn.B.race", "tjorn", "B", 93, "v123 = v70 hand order + mine (13,15), cap 40"),
    ("inari.A.race", "inari", "A", 78, "v100t TF seat-B order (point mirror), whole game"),
    ("inari.B.race", "inari", "B", 78, "v100t TF seat-B order, whole game"),
    ("varanger.A.race", "varanger", "A", 79, "v100u TF seat-B order (point mirror), whole game"),
    ("varanger.B.race", "varanger", "B", 79, "v100u TF seat-B order, whole game"),
]

INTERCEPT = [
    # (id, map, seat, v0, r2, r_arm (0 = none), r_from)
    ("aland.A.icpt", "aland", "A", 74, 64, 0, 0),
    ("dovre.A.icpt", "dovre", "A", 101, 50, 0, 150),
    ("fano.B.icpt", "fano", "B", 97, 36, 3, 0),
    ("samso.A.icpt", "samso", "A", 82, 64, 14, 0),
    ("sognefjord.A.icpt", "sognefjord", "A", 104, 53, 12, 0),
    ("tjorn.A.icpt", "tjorn", "A", 85, 50, 0, 0),
    ("tjorn.B.icpt", "tjorn", "B", 104, 45, 8, 0),
]


# ----------------------------------------------------------------------------------------------- helpers
def track(e):
    """[(round, x, y)] of a builder: its birth tile, then each move."""
    out = [(e["b"], e["x"], e["y"])]
    for r, x, y in e.get("p", []):
        out.append((r, x, y))
    return out


def at(tr, r):
    p = None
    for q in tr:
        if q[0] <= r:
            p = q
        else:
            break
    return (p[1], p[2]) if p else None


def ours(g):
    return g["us"]


def theirs(g):
    return "B" if g["us"] == "A" else "A"


def won(g):
    return g["winner"] == g["us"]


def structs(g, team, kinds=None):
    return [e for e in g["ents"] if e["t"] == team and e["k"] not in ("builder_bot", "core")
            and (kinds is None or e["k"] in kinds)]


def fate(g, e):
    if e["d"] is None:
        return "alive"
    for m in g["mines"]:
        if m[0] == e["d"] and (m[1], m[2]) == (e["x"], e["y"]) and m[3] == e["t"]:
            return "trig"
    if e["hm"] < e["hx"]:
        them = "B" if e["t"] == "A" else "A"
        if any(a[1] == them and (a[4], a[5]) == (e["x"], e["y"]) and e["b"] <= a[0] <= e["d"] for a in g["attacks"]):
            return "dug"
        if any(s["t"] == them and s["k"] == "spike" and max(abs(s["x"] - e["x"]), abs(s["y"] - e["y"])) <= 1
               and s["b"] < e["d"] and (s["d"] is None or s["d"] >= e["d"]) for s in g["ents"]):
            return "spiked"
        return "enemy"
    return "self"


def tile_item(g, it):
    us, them = ours(g), theirs(g)
    tiles = set(it["tiles"])
    r0, r1 = it["w"]
    kinds = None if it["kind"] == "any" else {it["kind"]}
    laid = [e for e in structs(g, us, kinds) if (e["x"], e["y"]) in tiles and r0 <= e["b"] <= r1]
    if it["kind"] == "any":
        laid = [e for e in laid if e["k"] in ("mine", "spike")]
    res = {"laid": len(laid), "tiles_laid": len({(e["x"], e["y"]) for e in laid}),
           "first": min((e["b"] for e in laid), default=None), "fates": collections.Counter(), "over": 0}
    for e in laid:
        res["fates"][fate(g, e)] += 1
        if e["d"] is not None and any(o["t"] == us and o["k"] != e["k"] and (o["x"], o["y"]) == (e["x"], e["y"])
                                      and o["b"] >= e["d"] for o in g["ents"]):
            res["over"] += 1
    # own buildings standing on listed tiles at any time (the tile is on my own lines)
    res["own_other"] = len({(o["x"], o["y"]) for o in structs(g, us) if (o["x"], o["y"]) in tiles
                            and o["k"] in ("conveyor", "splitter", "harvester")})
    ids = {e["id"] for e in laid}
    pt = collections.defaultdict(lambda: [0, 0])
    for e in laid:
        pt["%d,%d" % (e["x"], e["y"])][0] += 1
    for m in g["mines"]:
        if m[3] == us and m[4] == them and (m[1], m[2]) in tiles:
            pt["%d,%d" % (m[1], m[2])][1] += 1
    res["per_tile"] = dict(pt)
    res["kills"] = sum(1 for m in g["mines"] if m[3] == us and m[4] == them and m[5] == "builder_bot"
                       and (m[1], m[2]) in tiles)
    res["kills_laid"] = sum(1 for m in g["mines"] if m[3] == us and m[4] == them and (m[1], m[2]) in tiles
                            and any(e["id"] in ids and e["d"] == m[0] for e in laid))
    # enemy builders on the listed tiles inside the window, and whether a mine / building of ours stood there then
    visits = []
    for b in g["ents"]:
        if b["t"] != them or b["k"] != "builder_bot":
            continue
        seen = set()
        for r, x, y in track(b):
            if (x, y) in tiles and r0 <= r <= max(r1, 400) and (x, y) not in seen:
                seen.add((x, y))
                armed = any(e["k"] == "mine" and (e["x"], e["y"]) == (x, y) and e["b"] < r and (e["d"] is None or e["d"] >= r)
                            for e in structs(g, us, {"mine"}))
                visits.append((r, x, y, armed))
    res["visits"] = len(visits)
    res["visits_first"] = min((v[0] for v in visits), default=None)
    res["visits_unarmed"] = sum(1 for v in visits if not v[3])
    # enemy buildings on the listed tiles (the tile the item meant to deny)
    res["enemy_bld"] = sum(1 for e in structs(g, them) if (e["x"], e["y"]) in tiles and e["b"] <= max(r1, 400))
    return res


def landings(g, team, rmax):
    """[(round, x, y)] where a builder of `team` arrived by a jump (a move of more than one tile: a throw)."""
    out = []
    for b in g["ents"]:
        if b["t"] != team or b["k"] != "builder_bot":
            continue
        tr = track(b)
        for (r0, x0, y0), (r1, x1, y1) in zip(tr, tr[1:]):
            if r1 <= rmax and abs(x1 - x0) + abs(y1 - y0) > 1:
                out.append((r1, x1, y1))
    return out


def script_item(g, inv_seat):
    rs = inv_seat["race"]
    us = ours(g)
    cap = rs["cap"] or 1000
    builders = sorted([e for e in g["ents"] if e["t"] == us and e["k"] == "builder_bot"], key=lambda e: (e["b"], e["id"]))
    own = structs(g, us)
    on, late, miss = 0, 0, 0
    last_on = None
    mv_ok = mv_n = 0
    first_miss = None
    for k, ops in rs["ops"].items():
        k = int(k)
        bk = builders[k] if k < len(builders) else None
        tr = track(bk) if bk else []
        for o in ops:
            if o[1] > cap:
                continue
            if o[0] == "b":
                kind, x, y = o[2], o[3], o[4]
                hit = [e for e in own if e["k"] == kind and (e["x"], e["y"]) == (x, y) and o[1] <= e["b"] <= o[1] + 25]
                if hit and min(e["b"] for e in hit) <= o[1] + 3:
                    on += 1
                    last_on = max(last_on or 0, o[1])
                elif hit:
                    late += 1
                else:
                    miss += 1
                    first_miss = o[1] if first_miss is None else min(first_miss, o[1])
            elif o[0] == "m" and bk:
                mv_n += 1
                if at(tr, o[1]) == (o[2], o[3]):
                    mv_ok += 1
    n = on + late + miss
    # scripted builders that died while their order still ran (last op of that builder, capped), killed (took damage)
    # or gone without damage (self-destruct / race.die_now)
    deaths = []
    killed = []
    for k, ops in rs["ops"].items():
        k = int(k)
        if k >= len(builders):
            continue
        b = builders[k]
        end = min(cap, max(o[1] for o in ops))
        if b["d"] is not None and b["d"] <= end:
            deaths.append(b["d"])
            if b["hm"] < b["hx"]:
                killed.append((k, b["d"]) + (at(track(b), b["d"]) or (None, None)))
    stock = dict((r, s) for r, s in g["stock"])
    return {"builds": n, "on": on, "late": late, "miss": miss, "first_miss": first_miss, "last_on": last_on,
            "moves": mv_n, "moves_ok": mv_ok, "deaths_by_cap": len(deaths), "killed": killed,
            "stock_r5": stock.get(5), "stock_r10": stock.get(10)}


def intercept_item(g, spec):
    """Proxy: a spike of ours born at Chebyshev <= 1 of an enemy builder standing within r2 of my core (top-left) at that
    round, from r_from on (unspike / defense.rush / side.spike can make the same spike: an upper bound). armed: an enemy
    builder within r2 of my core by r_arm. effect: that builder dead within 16 rounds of the spike."""
    _, _, _, _, r2, r_arm, r_from = spec
    us, them = ours(g), theirs(g)
    cx, cy = g["core"][us]
    eb = [b for b in g["ents"] if b["t"] == them and b["k"] == "builder_bot"]
    trs = [(b, track(b)) for b in eb]

    def near(r):
        out = []
        for b, tr in trs:
            if b["b"] <= r and (b["d"] is None or b["d"] >= r):
                p = at(tr, r)
                if p and (p[0] - cx) ** 2 + (p[1] - cy) ** 2 <= r2:
                    out.append((b, p))
        return out

    armed = True
    if r_arm:
        armed = any(near(r) for r in range(0, r_arm + 1))
    sp = []
    kills = 0
    if armed:
        for e in structs(g, us, {"spike"}):
            if e["b"] < r_from:
                continue
            for b, p in near(e["b"]):
                if max(abs(p[0] - e["x"]), abs(p[1] - e["y"])) <= 1:
                    sp.append(e["b"])
                    if b["d"] is not None and b["d"] <= e["b"] + 16:
                        kills += 1
                    break
    return {"armed": armed, "spikes": len(sp), "first": min(sp, default=None), "kills": kills,
            "intruders": len({b["id"] for r in range(r_from, min(g["turns"], 400), 2) for b, _ in near(r)})}


def target_checks(g):
    """The enemy behaviour each item was written against, read off the enemy's moves (any version, any game)."""
    us, them = ours(g), theirs(g)
    m, s = g["map"], g["seat"]
    out = {}
    land = landings(g, them, 30)
    if m == "sognefjord" and s == "A":
        out["land_8_11_12_r10"] = sum(1 for r, x, y in land if (x, y) in ((8, 11), (8, 12)) and r <= 10)
        out["land_A_side_r12"] = sorted({(x, y) for r, x, y in land if x <= 16 and r <= 12})
    if m == "sognefjord" and s == "B":
        out["land_27_12_r10"] = sum(1 for r, x, y in land if (x, y) == (27, 12) and r <= 10)
        out["land_B_side_r12"] = sorted({(x, y) for r, x, y in land if x >= 19 and r <= 12})
    if m == "tjorn" and s == "B":
        out["land_13_15_r6"] = sum(1 for r, x, y in land if (x, y) == (13, 15) and r <= 6)
        out["land_r12"] = sorted({(x, y, r) for r, x, y in land if r <= 12})
        out["x21_walk"] = 0
        for b in g["ents"]:
            if b["t"] == them and b["k"] == "builder_bot":
                if any(x == 21 and y <= 12 for r, x, y in track(b) if r <= 400):
                    out["x21_walk"] += 1
    if m == "tjorn" and s == "A":
        out["enemy_bld_7_10_r30"] = [e["b"] for e in structs(g, them) if (e["x"], e["y"]) == (7, 10) and e["b"] <= 30]
    if m == "fano" and s == "A":
        out["near_8_6_r6"] = any(any((p[1] - 8) ** 2 + (p[2] - 6) ** 2 <= 2 and p[0] <= 6 for p in track(b))
                                 for b in g["ents"] if b["t"] == them and b["k"] == "builder_bot")
        cx, cy = g["core"][us]
        out["enemy_sent_r2_36_r20"] = any(e["k"] == "sentinel" and e["b"] <= 20 and (e["x"] - cx) ** 2 + (e["y"] - cy) ** 2 <= 36
                                          for e in structs(g, them))
    if m == "fano" and s == "B":
        out["near_10_7_r10_13"] = any(any((p[1] - 10) ** 2 + (p[2] - 7) ** 2 <= 2 and 10 <= p[0] <= 13 for p in track(b))
                                      for b in g["ents"] if b["t"] == them and b["k"] == "builder_bot")
    if m == "hallands" and s == "B":
        cx, cy = g["core"][us]
        tur = [e["b"] for e in structs(g, them, {"spike", "sentinel", "gunner", "launcher"})
               if e["b"] <= 150 and (max(abs(e["x"] - cx), abs(e["y"] - cy)) <= 4)]
        out["enemy_turret_near_core_r150"] = min(tur, default=None)
    if m == "dovre" and s == "A":
        cx, cy = g["core"][us]
        out["enemy_bot_near_core_r150"] = any(
            any(r >= 150 and max(abs(x - cx), abs(y - cy)) <= 5 for r, x, y in track(b))
            for b in g["ents"] if b["t"] == them and b["k"] == "builder_bot")
    return out


def hallands_b_raid(g):
    """v103 walking siege raiders: our builders that reach Chebyshev <= 3 of the enemy core block, and our spikes built
    there (the throw.siege spikes)."""
    us, them = ours(g), theirs(g)
    ex, ey = g["core"][them]
    reach = 0
    first = None
    for b in g["ents"]:
        if b["t"] == us and b["k"] == "builder_bot":
            for r, x, y in track(b):
                if max(abs(x - ex - 0.5) - 0.5, abs(y - ey - 0.5) - 0.5) <= 3:
                    reach += 1
                    first = r if first is None else min(first, r)
                    break
    sp = [e for e in structs(g, us, {"spike"}) if max(abs(e["x"] - ex - 0.5) - 0.5, abs(e["y"] - ey - 0.5) - 0.5) <= 3]
    return {"raiders_reached": reach, "first": first, "siege_spikes": len(sp),
            "enemy_core_dmg_by_us": None}


def dovre_home_guard(g):
    """v128 home.guard proxy: a builder of ours born at r >= 150 while an enemy builder stood within Chebyshev 4 of my core
    block in the 3 rounds before."""
    us, them = ours(g), theirs(g)
    cx, cy = g["core"][us]
    eb = [(b, track(b)) for b in g["ents"] if b["t"] == them and b["k"] == "builder_bot"]
    n = 0
    for b in g["ents"]:
        if b["t"] == us and b["k"] == "builder_bot" and b["b"] >= 150:
            for e, tr in eb:
                ok = False
                for r in range(b["b"] - 3, b["b"] + 1):
                    p = at(tr, r)
                    if p and e["b"] <= r and (e["d"] is None or e["d"] >= r) and \
                            max(abs(p[0] - cx - 0.5) - 0.5, abs(p[1] - cy - 0.5) - 0.5) <= 4:
                        ok = True
                if ok:
                    n += 1
                    break
    return {"guards": n}


def main():
    gd, inv_p, out_p = sys.argv[1], sys.argv[2], sys.argv[3]
    inv = json.load(open(inv_p))
    games = [json.load(open(f)) for f in sorted(glob.glob(os.path.join(gd, "*.json")))]
    res = {"n_games": len(games), "items": {}, "scripts": {}, "intercepts": {}, "targets": {}, "special": {}}

    def agg(key, rows):
        by = collections.defaultdict(list)
        for g, r in rows:
            by[opp_group(g["opp"])].append((g, r))
            by["ALL"].append((g, r))
        return key, by

    for it in ITEMS:
        rows = [(g, tile_item(g, it)) for g in games if g["map"] == it["map"] and g["seat"] == it["seat"]
                and g["version"] >= it["v0"]]
        out = {"spec": {k: v for k, v in it.items()}, "by_opp": {}, "games": []}
        by = collections.defaultdict(list)
        for g, r in rows:
            by[opp_group(g["opp"])].append((g, r))
            by["ALL"].append((g, r))
            out["games"].append({"gid": g["gid"], "v": g["version"], "opp": g["opp"], "W": won(g),
                                 **{k: (dict(v) if isinstance(v, collections.Counter) else v) for k, v in r.items()}})
        for o, lst in by.items():
            f = [r for _, r in lst if r["laid"]]
            fates = collections.Counter()
            for r in f:
                fates.update(r["fates"])
            out["by_opp"][o] = {
                "N": len(lst), "fired": len(f), "lays": sum(r["laid"] for r in f), "kills": sum(r["kills"] for _, r in lst),
                "kill_games": sum(1 for _, r in lst if r["kills"]), "fates": dict(fates),
                "over": sum(r["over"] for r in f), "own_line_games": sum(1 for _, r in lst if r["own_other"]),
                "visit_games": sum(1 for _, r in lst if r["visits"]), "visits": sum(r["visits"] for _, r in lst),
                "visits_unarmed": sum(r["visits_unarmed"] for _, r in lst),
                "enemy_bld_games": sum(1 for _, r in lst if r["enemy_bld"]),
                "W_fired": sum(1 for g, r in lst if r["laid"] and won(g)),
                "W_not": sum(1 for g, r in lst if not r["laid"] and won(g)),
                "first_med": sorted(r["first"] for r in f)[len(f) // 2] if f else None,
                "per_tile": {t: [sum(r["per_tile"].get(t, [0, 0])[0] for _, r in lst),
                                 sum(r["per_tile"].get(t, [0, 0])[1] for _, r in lst)]
                             for t in sorted({t for _, r in lst for t in r["per_tile"]})}}
        res["items"][it["id"]] = out

    for sid, m, s, v0, src in SCRIPTS:
        seat = inv["%s@%s" % (m, s)]
        rows = [(g, script_item(g, seat)) for g in games if g["map"] == m and g["seat"] == s and g["version"] >= v0]
        by = collections.defaultdict(list)
        for g, r in rows:
            by[opp_group(g["opp"])].append((g, r))
            by["ALL"].append((g, r))
        o = {"src": src, "cap": seat["race"]["cap"], "hold": seat["race"]["hold"], "by_opp": {}, "games": []}
        for g, r in rows:
            o["games"].append({"gid": g["gid"], "v": g["version"], "opp": g["opp"], "W": won(g), **r})
        for k, lst in by.items():
            rr = [r for _, r in lst]
            o["by_opp"][k] = {"N": len(rr), "builds": sum(r["builds"] for r in rr), "on": sum(r["on"] for r in rr),
                              "late": sum(r["late"] for r in rr), "miss": sum(r["miss"] for r in rr),
                              "moves": sum(r["moves"] for r in rr), "moves_ok": sum(r["moves_ok"] for r in rr),
                              "full_games": sum(1 for r in rr if r["miss"] == 0 and r["late"] == 0),
                              "deaths_by_cap": sum(r["deaths_by_cap"] for r in rr),
                              "killed": sum(len(r["killed"]) for r in rr),
                              "killed_games": sum(1 for r in rr if r["killed"]),
                              "first_miss_med": sorted(r["first_miss"] for r in rr if r["first_miss"] is not None)[
                                  len([1 for r in rr if r["first_miss"] is not None]) // 2]
                              if any(r["first_miss"] is not None for r in rr) else None,
                              "stock_r10_med": sorted(r["stock_r10"] or 0 for r in rr)[len(rr) // 2] if rr else None,
                              "W": sum(1 for g, _ in lst if won(g))}
        res["scripts"][sid] = o

    for spec in INTERCEPT:
        sid, m, s, v0 = spec[:4]
        rows = [(g, intercept_item(g, spec)) for g in games if g["map"] == m and g["seat"] == s and g["version"] >= v0]
        by = collections.defaultdict(list)
        for g, r in rows:
            by[opp_group(g["opp"])].append((g, r))
            by["ALL"].append((g, r))
        res["intercepts"][sid] = {k: {"N": len(l), "armed": sum(1 for _, r in l if r["armed"]),
                                      "spike_games": sum(1 for _, r in l if r["spikes"]),
                                      "spikes": sum(r["spikes"] for _, r in l), "kills16": sum(r["kills"] for _, r in l),
                                      "intruder_games": sum(1 for _, r in l if r["intruders"]),
                                      "W": sum(1 for g, _ in l if won(g))} for k, l in by.items()}

    # targets: every game of v >= 100 on that cell (the behaviour now), per opponent
    tg = collections.defaultdict(lambda: collections.defaultdict(list))
    for g in games:
        t = target_checks(g)
        if t:
            tg["%s.%s" % (g["map"], g["seat"])][opp_group(g["opp"])].append({"gid": g["gid"], "v": g["version"], "opp": g["opp"],
                                                                            "W": won(g), **t})
    res["targets"] = {k: dict(v) for k, v in tg.items()}

    hb = collections.defaultdict(list)
    for g in games:
        if g["map"] == "hallands" and g["seat"] == "B" and g["version"] >= 78:
            r = hallands_b_raid(g)
            hb[opp_group(g["opp"])].append(r)
            hb["ALL"].append(r)
    res["special"]["hallands.B.walkraid"] = {k: {"N": len(l), "reach_games": sum(1 for r in l if r["raiders_reached"]),
                                                 "raiders": sum(r["raiders_reached"] for r in l),
                                                 "siege_spike_games": sum(1 for r in l if r["siege_spikes"]),
                                                 "siege_spikes": sum(r["siege_spikes"] for r in l)} for k, l in hb.items()}
    dg = collections.defaultdict(list)
    for g in games:
        if g["map"] == "dovre" and g["seat"] == "A" and g["version"] >= 101:
            r = dovre_home_guard(g)
            dg[opp_group(g["opp"])].append((g, r))
            dg["ALL"].append((g, r))
    res["special"]["dovre.A.homeguard"] = {k: {"N": len(l), "guard_games": sum(1 for _, r in l if r["guards"]),
                                               "W": sum(1 for g, _ in l if won(g))} for k, l in dg.items()}
    json.dump(res, open(out_p, "w"), indent=1, default=list)
    # summary print
    for k, v in res["items"].items():
        a = v["by_opp"].get("ALL", {})
        print("%-22s N=%-3s fired=%-3s lays=%-4s kills=%-3s fates=%s over=%s ownline=%s visits=%s/%s unarmed=%s ebld=%s" % (
            k, a.get("N"), a.get("fired"), a.get("lays"), a.get("kills"), a.get("fates"), a.get("over"),
            a.get("own_line_games"), a.get("visit_games"), a.get("visits"), a.get("visits_unarmed"), a.get("enemy_bld_games")))


if __name__ == "__main__":
    main()
