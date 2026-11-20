#!/usr/bin/env python3
"""Per-game anatomy vs Lorem Ipsum (counts from tools/replay/decode.py events; no estimates).
Per game: titanium-collected stall round; our harvesters/conveyors/builders removed and the cause
(enemy fire by turret kind / enemy builder attack / no damage that round = self or other); enemy turret
placements (kind, round, distance to our core and to our nearest harvester); enemy launcher fires; enemy
builders near our core; our turrets; damage dealt to cores; who killed our core.
Usage: python3 -I anatomy.py games.json OUT.json"""
import json, sys
sys.path.insert(0, "/home/user/florent-code-league/tools/replay")
import decode
NEAR = 6  # Chebyshev distance from a core footprint counted as "near" (choice of this script)

def cheb(x, y, cx, cy):
    dx = max(cx - x, 0, x - (cx + 1)); dy = max(cy - y, 0, y - (cy + 1)); return max(dx, dy)

def analyse(g):
    D = decode.decode(g["replay"], True)
    us, them = g["us"], ("B" if g["us"] == "A" else "A")
    cores = {c["team"]: c for c in D["header"]["cores"]}
    cx, cy = cores[us]["pos"]; ex, ey = cores[them]["pos"]
    ev = D["events"]; R = D["rounds"]; T = len(R)
    life = {l["id"]: l for l in D["lifetimes"]}
    # titanium collected curve
    tc = [R[r][us]["titanium_collected"] for r in range(T)]
    tct = [R[r][them]["titanium_collected"] for r in range(T)]
    last_inc = max((r for r in range(1, T) if tc[r] > tc[r - 1]), default=None)
    last_inc_t = max((r for r in range(1, T) if tct[r] > tct[r - 1]), default=None)
    # fire / attack events indexed by (round, target tile)
    fire_at = {}; att_at = {}
    for e in ev:
        if e[1] == "fire" and e[2] == them: fire_at.setdefault((e[0], e[6], e[7]), []).append(e[3])
        if e[1] == "attack" and e[3] == them: att_at.setdefault((e[0], e[6], e[7]), []).append(e[2])
    dmg_by_id = {}
    for e in ev:
        if e[1] == "damage": dmg_by_id.setdefault(e[2], []).append(e)
    def cause(e):  # e = remove event of our entity
        r, i, x, y = e[0], e[2], e[5], e[6]
        ds = [d for d in dmg_by_id.get(i, []) if d[0] == r]
        if not ds: return "no_damage"
        k = fire_at.get((r, x, y)); a = att_at.get((r, x, y))
        if k: return "fire_" + "+".join(sorted(set(k)))
        if a: return "enemy_builder_attack"
        return "damage_other"
    removed = {}
    for e in ev:
        if e[1] == "remove" and e[3] == us and e[4] in ("harvester", "conveyor", "splitter", "builder_bot") + decode.TURRETS:
            removed.setdefault(e[4], []).append([e[0], cause(e), e[5], e[6]])
    # damage dealt to our buildings by enemy, by attacker class, first round
    our_dmg = {}
    for e in ev:
        if e[1] == "damage" and e[3] == us and e[4] != "core":
            r, x, y = e[0], e[5], e[6]
            k = fire_at.get((r, x, y)); a = att_at.get((r, x, y))
            src = ("fire_" + "+".join(sorted(set(k)))) if k else ("enemy_builder_attack" if a else "other")
            s = our_dmg.setdefault(e[4], {}).setdefault(src, {"hp": 0, "first": e[0]}); s["hp"] += -e[7]
    # our harvesters
    harv = [l for l in D["lifetimes"] if l["team"] == us and l["kind"] == "harvester"]
    def harv_alive(r): return sum(1 for l in harv if l["born"] <= r and (l["died"] is None or l["died"] > r))
    harvs = {r: harv_alive(r) for r in (25, 50, 75, 100, 150, 200, 300, 500, 999) if r < T}
    eharv = [l for l in D["lifetimes"] if l["team"] == them and l["kind"] == "harvester"]
    eharvs = {r: sum(1 for l in eharv if l["born"] <= r and (l["died"] is None or l["died"] > r)) for r in (25, 50, 75, 100, 150, 200, 300, 500, 999) if r < T}
    # enemy turrets placed
    def near_harv(x, y, r):
        ds = [max(abs(l["x"] - x), abs(l["y"] - y)) for l in harv if l["born"] <= r and (l["died"] is None or l["died"] > r)]
        return min(ds) if ds else None
    eturr = [dict(kind=e[4], r=e[0], x=e[5], y=e[6], d_ourcore=cheb(e[5], e[6], cx, cy), d_theircore=cheb(e[5], e[6], ex, ey),
                  d_ourharv=near_harv(e[5], e[6], e[0])) for e in ev if e[1] == "place" and e[3] == them and e[4] in decode.TURRETS]
    oturr = [dict(kind=e[4], r=e[0], x=e[5], y=e[6], d_ourcore=cheb(e[5], e[6], cx, cy), d_theircore=cheb(e[5], e[6], ex, ey))
             for e in ev if e[1] == "place" and e[3] == us and e[4] in decode.TURRETS]
    # enemy fire events by kind and target owner
    tile_us = {}
    efire = {}
    for e in ev:
        if e[1] == "fire" and e[2] == them:
            efire.setdefault(e[3], []).append(e[0])
    e_launch = [[e[0], e[4], e[5], e[6], e[7]] for e in ev if e[1] == "fire" and e[2] == them and e[3] == "launcher"]
    o_launch = [[e[0], e[4], e[5], e[6], e[7]] for e in ev if e[1] == "fire" and e[2] == us and e[3] == "launcher"]
    # our builder positions vs enemy launcher throws: was one of OUR builders moved to the throw target that round?
    ob = [l for l in D["lifetimes"] if l["team"] == us and l["kind"] == "builder_bot"]
    eb = [l for l in D["lifetimes"] if l["team"] == them and l["kind"] == "builder_bot"]
    def at_round(l, r):
        hits = [p for p in l.get("path", []) if p[0] == r]
        return hits
    thrown_ours = []
    for (r, fx, fy, tx, ty) in e_launch:
        for l in ob:
            if any(p[1] == tx and p[2] == ty for p in at_round(l, r)): thrown_ours.append([r, l["id"], tx, ty])
    thrown_theirs = []
    for (r, fx, fy, tx, ty) in e_launch:
        for l in eb:
            if any(p[1] == tx and p[2] == ty for p in at_round(l, r)): thrown_theirs.append([r, l["id"], fx, fy, tx, ty, cheb(tx, ty, cx, cy)])
    def pos_at(l, r):
        if l["born"] > r or (l["died"] is not None and l["died"] < r): return None
        x, y = l["x"], l["y"]
        for pr, px, py in l.get("path", []):
            if pr <= r: x, y = px, py
            else: break
        return x, y
    first_eb_near = next((r for r in range(T) for l in eb if (p := pos_at(l, r)) and cheb(p[0], p[1], cx, cy) <= NEAR), None)
    ob_count = {r: sum(1 for l in ob if pos_at(l, r)) for r in (25, 50, 100, 200, 500) if r < T}
    eb_count = {r: sum(1 for l in eb if pos_at(l, r)) for r in (25, 50, 100, 200, 500) if r < T}
    # core damage
    def core_dmg(team):
        cid = cores[team]["id"]
        ds = [e for e in ev if e[1] == "damage" and e[2] == cid]
        by = {}
        for d in ds:
            k = fire_at.get((d[0], d[5], d[6])) if team == us else None
            by_src = None
            for f in (e for e in ev if False): pass
            by[d[0]] = by.get(d[0], 0) + (-d[7])
        return {"first": ds[0][0] if ds else None, "total": sum(-d[7] for d in ds), "rounds": len(by)}
    # who shot our core: fire events to our core tiles by kind
    ctiles = {(cx + i, cy + j) for i in (0, 1) for j in (0, 1)}
    etiles = {(ex + i, ey + j) for i in (0, 1) for j in (0, 1)}
    shot_our_core = {}; shot_their_core = {}
    for e in ev:
        if e[1] == "fire" and e[2] == them and (e[6], e[7]) in ctiles: shot_our_core.setdefault(e[3], []).append(e[0])
        if e[1] == "fire" and e[2] == us and (e[6], e[7]) in etiles: shot_their_core.setdefault(e[3], []).append(e[0])
    att_our_core = [e[0] for e in ev if e[1] == "attack" and e[3] == them and (e[6], e[7]) in ctiles]
    att_their_core = [e[0] for e in ev if e[1] == "attack" and e[3] == us and (e[6], e[7]) in etiles]
    # siege turrets = enemy turrets that shot our core: placement round, distance
    siege = {}
    for e in ev:
        if e[1] == "fire" and e[2] == them and (e[6], e[7]) in ctiles:
            siege.setdefault((e[4], e[5]), {"kind": e[3], "x": e[4], "y": e[5], "first_shot": e[0], "d": cheb(e[4], e[5], cx, cy)})
    for s in siege.values():
        s["born"] = min((l["born"] for l in D["lifetimes"] if l["team"] == them and (l["x"], l["y"]) == (s["x"], s["y"]) and l["kind"] == s["kind"] and l["born"] <= s["first_shot"]), default=None)
    ammo = {r: R[r][us]["ammo"] for r in (50, 100, 200, 300) if r < T}
    volt = {r: R[r][us]["voltium_collected"] for r in (50, 100, 200, 300) if r < T}
    eammo = {r: R[r][them]["voltium_collected"] for r in (50, 100, 200, 300) if r < T}
    our_shots = {}
    for e in ev:
        if e[1] == "fire" and e[2] == us: our_shots.setdefault(e[3], 0); our_shots[e[3]] += 1
    out = dict(id=g["id"], W=g["won"], T=T, wc=g["win_condition"],
               ti_us_last_increase=last_inc, ti_us_at_last_increase=tc[last_inc] if last_inc else 0, ti_us_final=tc[-1],
               ti_them_last_increase=last_inc_t, ti_them_final=tct[-1],
               our_harv_built=len(harv), our_harv_alive=harvs, their_harv_built=len(eharv), their_harv_alive=eharvs,
               removed={k: {"n": len(v), "by_cause": {c: sum(1 for x in v if x[1] == c) for c in sorted({x[1] for x in v})},
                            "first5": v[:5]} for k, v in removed.items()},
               our_bldg_damage=our_dmg,
               enemy_turrets=eturr, our_turrets=oturr,
               enemy_fire_counts={k: len(v) for k, v in efire.items()}, enemy_fire_first={k: v[0] for k, v in efire.items()},
               our_fire_counts=our_shots,
               enemy_launch_n=len(e_launch), enemy_launch_first=e_launch[:3], thrown_ours=thrown_ours[:10], n_thrown_ours=len(thrown_ours),
               thrown_theirs_n=len(thrown_theirs), thrown_theirs_near_ourcore=[t for t in thrown_theirs if t[6] <= NEAR][:10],
               our_launch_n=len(o_launch),
               first_enemy_builder_near_our_core=first_eb_near, our_builders_alive=ob_count, their_builders_alive=eb_count,
               our_builders_total=len(ob), their_builders_total=len(eb),
               shot_our_core={k: [len(v), v[0], v[-1]] for k, v in shot_our_core.items()}, enemy_builder_attacks_our_core=[len(att_our_core), att_our_core[:1]],
               shot_their_core={k: [len(v), v[0], v[-1]] for k, v in shot_their_core.items()}, our_builder_attacks_their_core=[len(att_their_core), att_their_core[:1]],
               siege=sorted(siege.values(), key=lambda s: s["first_shot"]),
               our_core_hp_end=R[-1][us]["core_hp"], their_core_hp_end=R[-1][them]["core_hp"],
               our_voltium_collected=volt, their_voltium_collected=eammo, our_ammo=ammo)
    return out

G = json.load(open(sys.argv[1]))["games"]
res = []
for g in G:
    a = analyse(g); res.append(a)
    print(json.dumps(a))
json.dump(res, open(sys.argv[2], "w"), indent=1)
