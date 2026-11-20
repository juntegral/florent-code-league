#!/usr/bin/env python3
"""Per-game siege anatomy vs The Flotte Experience (counts from decode.py events; no estimates).
For each game: enemy turrets that fired at a tile of our core ("siege turrets"), their placement rounds and distances,
enemy builders near our core, our response (fire / builder attacks / kills on siege turrets), our ammo, core hp.
Usage: python3 -I anatomy.py games.json OUT.json"""
import json, os, sys
sys.path.insert(0, "/home/user/florent-code-league/tools/replay")
import decode
NEAR = 6   # Chebyshev distance from our core footprint counted as "near our core" (choice of this script)

def cheb(x, y, cx, cy):  # Chebyshev distance from (x,y) to the 2x2 footprint with top-left (cx,cy)
    dx = max(cx - x, 0, x - (cx + 1)); dy = max(cy - y, 0, y - (cy + 1))
    return max(dx, dy)

def analyse(g):
    D = decode.decode(g["replay"], True)
    us, them = g["us"], ("B" if g["us"] == "A" else "A")
    core = [c for c in D["header"]["cores"] if c["team"] == us][0]["pos"]
    ecore = [c for c in D["header"]["cores"] if c["team"] == them][0]["pos"]
    cx, cy = core; ex, ey = ecore
    coretiles = {(cx + i, cy + j) for i in (0, 1) for j in (0, 1)}
    ecoretiles = {(ex + i, ey + j) for i in (0, 1) for j in (0, 1)}
    life = {l["id"]: l for l in D["lifetimes"]}
    ev = D["events"]; R = D["rounds"]; T = len(R)
    # live entity positions per round for builder proximity: replay paths
    turret_at = {}  # (x,y,team) -> list of (born, died, id, kind)
    for l in D["lifetimes"]:
        if l["kind"] in decode.TURRETS:
            turret_at.setdefault((l["x"], l["y"], l["team"]), []).append(l)
    def turret_from(r, x, y, team):
        for l in turret_at.get((x, y, team), []):
            if l["born"] <= r and (l["died"] is None or l["died"] >= r):
                return l
        return None
    siege = {}   # id -> {kind, born, x, y, dist, first_shot, shots}
    core_shots = []
    our_shots_at = {}  # target id -> count
    for e in ev:
        if e[1] == "fire" and e[2] == them and (e[6], e[7]) in coretiles:
            l = turret_from(e[0], e[4], e[5], them)
            if l is None: continue
            s = siege.setdefault(l["id"], {"id": l["id"], "kind": l["kind"], "born": l["born"], "died": l["died"], "x": l["x"], "y": l["y"],
                                           "dir": l["dir"], "dist": cheb(l["x"], l["y"], cx, cy), "first_shot": e[0], "shots": 0})
            s["shots"] += 1; core_shots.append(e[0])
    # who damaged our core (by round)
    core_id = [c for c in D["header"]["cores"] if c["team"] == us][0]["id"]
    core_dmg = [e for e in ev if e[1] == "damage" and e[2] == core_id]
    core_dead = next((e[0] for e in ev if e[1] == "remove" and e[2] == core_id), None)
    ecore_id = [c for c in D["header"]["cores"] if c["team"] == them][0]["id"]
    ecore_dmg = [e for e in ev if e[1] == "damage" and e[2] == ecore_id]
    # enemy turrets placed near our core (whether they shot it or not)
    enemy_near = [dict(kind=e[4], r=e[0], x=e[5], y=e[6], dist=cheb(e[5], e[6], cx, cy)) for e in ev
                  if e[1] == "place" and e[3] == them and e[4] in decode.TURRETS and cheb(e[5], e[6], cx, cy) <= NEAR]
    # our turrets near our core
    our_near = [dict(kind=e[4], r=e[0], x=e[5], y=e[6], dist=cheb(e[5], e[6], cx, cy)) for e in ev
                if e[1] == "place" and e[3] == us and e[4] in decode.TURRETS and cheb(e[5], e[6], cx, cy) <= NEAR]
    our_turrets = [dict(kind=e[4], r=e[0], x=e[5], y=e[6], dist_own=cheb(e[5], e[6], cx, cy), dist_enemy=cheb(e[5], e[6], ex, ey))
                   for e in ev if e[1] == "place" and e[3] == us and e[4] in decode.TURRETS]
    # enemy builders: per round, positions via path
    def pos_at(l, r):
        if l["born"] > r or (l["died"] is not None and l["died"] < r): return None
        x, y = l["x"], l["y"]
        for pr, px, py in l.get("path", []):
            if pr <= r: x, y = px, py
            else: break
        return x, y
    eb = [l for l in D["lifetimes"] if l["team"] == them and l["kind"] == "builder_bot"]
    ob = [l for l in D["lifetimes"] if l["team"] == us and l["kind"] == "builder_bot"]
    near_series = []
    first_eb_near = None
    for r in range(T):
        n = sum(1 for l in eb if (p := pos_at(l, r)) and cheb(p[0], p[1], cx, cy) <= NEAR)
        m = sum(1 for l in ob if (p := pos_at(l, r)) and cheb(p[0], p[1], cx, cy) <= NEAR)
        o_far = sum(1 for l in ob if (p := pos_at(l, r)) and cheb(p[0], p[1], ex, ey) <= NEAR)
        near_series.append((r, n, m, o_far))
        if n and first_eb_near is None: first_eb_near = r
    # siege start = first placement round of a turret that later shot our core
    s_start = min((s["born"] for s in siege.values()), default=None)
    first_shot = min(core_shots) if core_shots else None
    # our response to siege turrets: our fire at their tile while alive, our builder attacks at their tile, damage taken, removed before our core died
    resp = {"our_fire_at_siege": 0, "our_builder_attacks_on_siege": 0, "siege_damage_taken": 0, "siege_killed": 0, "siege_killed_rounds": []}
    sid_tiles = {(s["x"], s["y"]): s for s in siege.values()}
    for e in ev:
        if e[1] == "fire" and e[2] == us and (e[6], e[7]) in sid_tiles:
            s = sid_tiles[(e[6], e[7])]
            if s["born"] <= e[0] and (s["died"] is None or s["died"] >= e[0]): resp["our_fire_at_siege"] += 1
        if e[1] == "attack" and e[3] == us and (e[6], e[7]) in sid_tiles:
            s = sid_tiles[(e[6], e[7])]
            if s["born"] <= e[0] and (s["died"] is None or s["died"] >= e[0]): resp["our_builder_attacks_on_siege"] += 1
        if e[1] == "damage" and e[2] in siege: resp["siege_damage_taken"] += -e[7]
    for s in siege.values():
        if s["died"] is not None and (core_dead is None or s["died"] < core_dead):
            resp["siege_killed"] += 1; resp["siege_killed_rounds"].append(s["died"])
    # our fire overall, by target class
    our_fire = {"total": 0, "at_enemy_builder_or_bldg": 0}
    for e in ev:
        if e[1] == "fire" and e[2] == us: our_fire["total"] += 1
    def snap(r):
        if r is None or r >= T: return None
        a, b = R[r][us], R[r][them]
        return {"r": r, "us": {k: a[k] for k in ("titanium", "titanium_collected", "voltium", "voltium_collected", "ammo", "units", "core_hp")} | {"kinds": a["kinds"]},
                "them": {k: b[k] for k in ("titanium", "titanium_collected", "voltium", "voltium_collected", "ammo", "units", "core_hp")} | {"kinds": b["kinds"]}}
    near_at = lambda r: None if r is None else near_series[r]
    # enemy builders that ever came near our core, and when they were born
    eb_near_ids = sorted({l["id"] for l in eb for r in range(T) if (p := pos_at(l, r)) and cheb(p[0], p[1], cx, cy) <= NEAR})
    # siege-turret builders: enemy build_action at siege tiles
    builders_of_siege = sorted({e[2] for e in ev if e[1] == "build_action" and e[3] == them and (e[6], e[7]) in sid_tiles})
    # enemy launcher throws: our builders? (launcher has no fire event semantics known) -> count enemy launcher fire events
    e_launch = [e[0] for e in ev if e[1] == "fire" and e[2] == them and e[3] == "launcher"]
    # enemy spikes: placements and our buildings they killed
    e_spikes = [dict(r=e[0], x=e[5], y=e[6], dist_our_core=cheb(e[5], e[6], cx, cy), dist_their_core=cheb(e[5], e[6], ex, ey))
                for e in ev if e[1] == "place" and e[3] == them and e[4] == "spike"]
    e_sentinels = [dict(r=e[0], x=e[5], y=e[6], dist_our_core=cheb(e[5], e[6], cx, cy), dist_their_core=cheb(e[5], e[6], ex, ey))
                   for e in ev if e[1] == "place" and e[3] == them and e[4] == "sentinel"]
    # ammo series of both teams every 10 rounds
    ammo = [(r, R[r][us]["ammo"], R[r][us]["voltium_collected"], R[r][them]["ammo"], R[r][them]["voltium_collected"]) for r in range(0, T, 10)]
    # our first voltium harvester
    v_h = {}
    rp = decode.read_replay(g["replay"])
    # harvester resource type from lifetimes is not kept: infer from ore tile under it
    rows = D["header"]["rows"]
    def ore(x, y):
        try: return rows[y][x]
        except Exception: return None
    for tm in (us, them):
        hs = [l for l in D["lifetimes"] if l["team"] == tm and l["kind"] == "harvester"]
        vh = sorted(l["born"] for l in hs if ore(l["x"], l["y"]) == "4")
        th = sorted(l["born"] for l in hs if ore(l["x"], l["y"]) == "2")
        v_h["us" if tm == us else "them"] = {"voltium_harvesters": len(vh), "first_voltium_harvester": vh[0] if vh else None,
                                            "titanium_harvesters": len(th)}
    return {"id": g["id"], "won": g["won"], "map": g["map"], "us": us, "turns": T, "win_condition": D["result"]["win_condition"],
            "our_core": core, "enemy_core": ecore, "core_dead": core_dead,
            "siege_start": s_start, "first_core_shot": first_shot, "siege_turrets": sorted(siege.values(), key=lambda s: s["born"]),
            "n_siege_turrets": len(siege), "siege_kinds": {k: sum(1 for s in siege.values() if s["kind"] == k) for k in {s["kind"] for s in siege.values()}},
            "core_shots": len(core_shots), "core_damage_by_kind": None,
            "first_enemy_builder_near": first_eb_near, "near_at_siege_start": near_at(s_start), "near_at_first_shot": near_at(first_shot),
            "enemy_builders_ever_near": len(eb_near_ids), "builders_of_siege": len(builders_of_siege),
            "max_enemy_builders_near": max(n for _, n, _, _ in near_series),
            "response": resp, "our_fire_total": our_fire["total"],
            "enemy_turrets_near": enemy_near, "our_turrets_near": our_near, "our_turrets": our_turrets,
            "snap_siege_start": snap(s_start), "snap_first_shot": snap(first_shot),
            "enemy_core_damage": sum(-e[7] for e in ecore_dmg), "enemy_core_first_dmg": ecore_dmg[0][0] if ecore_dmg else None,
            "our_core_damage": sum(-e[7] for e in core_dmg),
            "e_launcher_fire_rounds": e_launch, "e_spikes": e_spikes, "e_sentinels": e_sentinels, "ammo_series": ammo, "harvesters": v_h,
            "near_series": near_series}

G = json.load(open(sys.argv[1]))["games"]
out = [analyse(g) for g in G]
json.dump(out, open(sys.argv[2], "w"), indent=1)
for a in out:
    print("%-26s %s T=%4d dead=%s siege_start=%s first_shot=%s n_siege=%d %s shots=%d eb_first_near=%s near@start(eb,ob)=%s eb_ever_near=%d resp=%s"
          % (a["id"], "W" if a["won"] else "L", a["turns"], a["core_dead"], a["siege_start"], a["first_core_shot"], a["n_siege_turrets"], a["siege_kinds"],
             a["core_shots"], a["first_enemy_builder_near"], a["near_at_siege_start"][1:3] if a["near_at_siege_start"] else None, a["enemy_builders_ever_near"], a["response"]))
