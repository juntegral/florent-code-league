#!/usr/bin/env python3
"""Core ring occupancy. "ring" = the 8 tiles orthogonally adjacent to the 2x2 core footprint: the only tiles from which a
conveyor (R-CNV-02) or harvester (R-HAR-01) delivers into the core. "spawn ring" = those 8 plus the 4 diagonal corners
(12 tiles, R-CORE-02, doc:897).
Per game and side: enemy barriers placed (total, on our ring+corners), first enemy barrier on our ring, round when
enemy buildings first held >= 8 / 12 of our ring tiles, our builder spawns after that, our titanium_collected
last increase. Counts from decode.py lifetimes. Usage: python3 -I ring.py games.json OUT.json"""
import json, sys
sys.path.insert(0, "/home/user/florent-code-league/tools/replay")
import decode

def ring_tiles(cx, cy):
    blk = {(cx + i, cy + j) for i in range(-1, 3) for j in range(-1, 3)}  # 4x4 block
    foot = {(cx + i, cy + j) for i in (0, 1) for j in (0, 1)}
    corners = {(cx - 1, cy - 1), (cx + 2, cy - 1), (cx - 1, cy + 2), (cx + 2, cy + 2)}
    return blk - foot - corners, corners

def side(D, us, them, T):
    cores = {c["team"]: c for c in D["header"]["cores"]}
    cx, cy = cores[us]["pos"]
    ring, corners = ring_tiles(cx, cy)
    L = D["lifetimes"]; ev = D["events"]; R = D["rounds"]
    eb = [l for l in L if l["team"] == them and l["kind"] not in ("builder_bot", "core")]
    ob = [l for l in L if l["team"] == us and l["kind"] not in ("builder_bot", "core")]
    def held(r, ls, tiles):
        return {(l["x"], l["y"]): l["kind"] for l in ls if (l["x"], l["y"]) in tiles and l["born"] <= r and (l["died"] is None or l["died"] > r)}
    series = {}
    first8 = first12 = first1 = None
    walls = {(x, y) for y, row in enumerate(D["header"]["rows"]) for x, c in enumerate(row) if c in "15"}
    spawn = ring | corners
    nowall_ring = len(ring - walls)
    spawn_blocked_first = None
    for r in range(T):
        h = held(r, eb, ring)
        n = len(h)
        if n >= 1 and first1 is None: first1 = r
        if n >= nowall_ring and first8 is None: first8 = r
        if spawn_blocked_first is None and r % 1 == 0:
            occ = set(held(r, eb, spawn)) | set(held(r, ob, spawn)) | (spawn & walls)
            if len(occ) >= 12: spawn_blocked_first = r
        if r in (10, 20, 30, 40, 50, 75, 100, 150, 200, 300, 500, 999):
            o = held(r, ob, ring)
            series[r] = {"enemy_on_ring": n, "enemy_kinds": sorted(set(h.values())), "ours_on_ring": len(o),
                         "free": nowall_ring - n - len(o)}
    barr_tot = sum(1 for e in ev if e[1] == "place" and e[3] == them and e[4] == "barrier")
    barr_ring = sum(1 for e in ev if e[1] == "place" and e[3] == them and e[4] == "barrier" and (e[5], e[6]) in ring | corners)
    barr_ring_first = next((e[0] for e in ev if e[1] == "place" and e[3] == them and e[4] == "barrier" and (e[5], e[6]) in ring | corners), None)
    max_ring = max(len(held(r, eb, ring)) for r in range(0, T, 5))
    spawns = [e[0] for e in ev if e[1] == "place" and e[3] == us and e[4] == "builder_bot"]
    tc = [R[r][us]["titanium_collected"] for r in range(T)]
    last_inc = max((r for r in range(1, T) if tc[r] > tc[r - 1]), default=None)
    # our attacks on enemy buildings on our ring
    ring_ids = {l["id"]: l for l in eb if (l["x"], l["y"]) in ring | corners}
    att_ring = sum(1 for e in ev if e[1] == "attack" and e[3] == us and any((l["x"], l["y"]) == (e[6], e[7]) and l["born"] <= e[0] and (l["died"] is None or l["died"] >= e[0]) for l in ring_ids.values()))
    ring_killed = sum(1 for l in ring_ids.values() if l["died"] is not None and l["died"] < T - 1)
    return dict(barriers_total=barr_tot, barriers_on_ring_or_corner=barr_ring, first_barrier_on_ring=barr_ring_first,
                first_enemy_on_ring=first1, delivery_ring_nonwall=nowall_ring, first_ring_all_enemy=first8, first_spawn_ring_full=spawn_blocked_first, max_enemy_on_ring=max_ring,
                ring_series=series, builder_spawns=spawns, ti_last_increase=last_inc,
                our_attacks_on_enemy_ring_buildings=att_ring, enemy_ring_buildings_destroyed=ring_killed)

G = json.load(open(sys.argv[1]))["games"]
res = []
for g in G:
    D = decode.decode(g["replay"], True)
    us, them = g["us"], ("B" if g["us"] == "A" else "A")
    T = len(D["rounds"])
    a = {"id": g["id"], "W": g["won"], "T": T, "on_our_core": side(D, us, them, T), "on_their_core": side(D, them, us, T)}
    res.append(a)
    o, t = a["on_our_core"], a["on_their_core"]
    print(g["id"], "W" if g["won"] else "L", T, "| OUR CORE: barr", o["barriers_total"], "ring", o["barriers_on_ring_or_corner"], "first", o["first_barrier_on_ring"],
          "nonwall", o["delivery_ring_nonwall"], "sealed", o["first_ring_all_enemy"], "spawnfull", o["first_spawn_ring_full"], "max", o["max_enemy_on_ring"], "spawns", o["builder_spawns"], "tiLast", o["ti_last_increase"],
          "ourAtt", o["our_attacks_on_enemy_ring_buildings"], "killed", o["enemy_ring_buildings_destroyed"],
          "| THEIR CORE: barr", t["barriers_total"], "ring", t["barriers_on_ring_or_corner"], "max", t["max_enemy_on_ring"], "tiLast", t["ti_last_increase"])
json.dump(res, open(sys.argv[2], "w"), indent=1)
