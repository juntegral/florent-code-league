#!/usr/bin/env python3
"""Second pass over the siege: who damaged the siege sentinels, our defences placed before the siege, rebuilds on the
same tile, siege sentinel distances, our builders at siege start, our ammo, time to core death.
Usage: python3 -I siege_detail.py games.json anatomy.json OUT.json"""
import json, sys
sys.path.insert(0, "/home/user/florent-code-league/tools/replay")
import decode
G = {g["id"]: g for g in json.load(open(sys.argv[1]))["games"]}
A = json.load(open(sys.argv[2]))
def cheb(x, y, cx, cy):
    dx = max(cx - x, 0, x - (cx + 1)); dy = max(cy - y, 0, y - (cy + 1)); return max(dx, dy)
out = []
for a in A:
    if not a["siege_turrets"]:
        continue
    g = G[a["id"]]; us = a["us"]; them = "B" if us == "A" else "A"
    D = decode.decode(g["replay"], True); ev = D["events"]; life = {l["id"]: l for l in D["lifetimes"]}
    cx, cy = a["our_core"]; ss = a["siege_start"]
    sid = {s["id"]: s for s in a["siege_turrets"]}
    # our turrets alive per round (for attribution)
    ours = [l for l in D["lifetimes"] if l["team"] == us and l["kind"] in decode.TURRETS]
    fires_by_round = {}
    for e in ev:
        if e[1] == "fire" and e[2] == us:
            fires_by_round.setdefault(e[0], []).append(e)
    dmg_by = {"gunner": 0, "sentinel": 0, "spike": 0, "builder": 0, "unattributed": 0}
    attacks = {}
    for e in ev:
        if e[1] == "attack" and e[3] == us:
            attacks.setdefault(e[0], []).append((e[6], e[7]))
    for e in ev:
        if e[1] == "damage" and e[2] in sid:
            r, x, y, d = e[0], e[5], e[6], -e[7]
            src = None
            for f in fires_by_round.get(r, []):
                k = f[3]
                if k in ("gunner", "sentinel") and (f[6], f[7]) == (x, y): src = k; break
                if k == "spike" and max(abs(f[4] - x), abs(f[5] - y)) <= 1: src = "spike"; break
            if src is None and (x, y) in attacks.get(r, []): src = "builder"
            dmg_by[src or "unattributed"] += d
    pre_def = [(l["kind"], l["born"], cheb(l["x"], l["y"], cx, cy)) for l in ours if l["born"] < ss and cheb(l["x"], l["y"], cx, cy) <= 6
               and (l["died"] is None or l["died"] >= ss)]
    post_def = [(l["kind"], l["born"]) for l in ours if ss <= l["born"] <= (a["core_dead"] or 10**6) and cheb(l["x"], l["y"], cx, cy) <= 6]
    tiles = {}
    for s in a["siege_turrets"]:
        tiles[(s["x"], s["y"])] = tiles.get((s["x"], s["y"]), 0) + 1
    rebuilt = sum(n - 1 for n in tiles.values())
    dists = [s["dist"] for s in a["siege_turrets"]]
    # our builders at siege start: total, within 6 of own core, within 6 of enemy core
    ex, ey = a["enemy_core"]
    def pos_at(l, r):
        if l["born"] > r or (l["died"] is not None and l["died"] < r): return None
        x, y = l["x"], l["y"]
        for pr, px, py in l.get("path", []):
            if pr <= r: x, y = px, py
            else: break
        return x, y
    ob = [l for l in D["lifetimes"] if l["team"] == us and l["kind"] == "builder_bot"]
    eb = [l for l in D["lifetimes"] if l["team"] == them and l["kind"] == "builder_bot"]
    pos_ob = [p for l in ob if (p := pos_at(l, ss))]
    pos_eb = [p for l in eb if (p := pos_at(l, ss))]
    # enemy builders that performed build actions on siege tiles
    stiles = set(tiles)
    sb = sorted({e[2] for e in ev if e[1] == "build_action" and e[3] == them and (e[6], e[7]) in stiles})
    sb_killed = [life[i]["died"] for i in sb if life[i]["died"] is not None and (a["core_dead"] is None or life[i]["died"] <= a["core_dead"])]
    # our core heals during the siege, core hp at siege start + 20
    heals = sum(1 for e in ev if e[1] == "heal" and e[3] == us and ss <= e[0] and (e[6], e[7]) in {(cx + i, cy + j) for i in (0, 1) for j in (0, 1)})
    rec = {"id": a["id"], "won": a["won"], "siege_start": ss, "core_dead": a["core_dead"],
           "rounds_siege_to_death": (a["core_dead"] - ss) if a["core_dead"] is not None else None,
           "n_siege": len(sid), "dist_hist": {d: dists.count(d) for d in sorted(set(dists))}, "n_at_d_ge4": sum(d >= 4 for d in dists),
           "n_at_d_le3": sum(d <= 3 for d in dists),
           "distinct_tiles": len(tiles), "rebuilt_same_tile": rebuilt,
           "siege_dmg_by_our_source": dmg_by, "our_turrets_near_before_siege": pre_def, "our_turrets_near_after_siege_start": post_def,
           "our_builders_at_start": len(pos_ob), "our_builders_near_own_core": sum(cheb(x, y, cx, cy) <= 6 for x, y in pos_ob),
           "our_builders_near_enemy_core": sum(cheb(x, y, ex, ey) <= 6 for x, y in pos_ob),
           "enemy_builders_at_start": len(pos_eb), "enemy_builders_near_our_core": sum(cheb(x, y, cx, cy) <= 6 for x, y in pos_eb),
           "enemy_siege_builders": len(sb), "enemy_siege_builders_killed_before_core": len(sb_killed),
           "our_core_heals_during_siege": heals,
           "our_ammo_at_start": a["snap_siege_start"]["us"]["ammo"], "our_voltium_collected_at_start": a["snap_siege_start"]["us"]["voltium_collected"],
           "their_ammo_at_start": a["snap_siege_start"]["them"]["ammo"],
           "our_ti_stored_at_start": a["snap_siege_start"]["us"]["titanium"], "their_ti_stored_at_start": a["snap_siege_start"]["them"]["titanium"]}
    out.append(rec)
    print(json.dumps(rec))
json.dump(out, open(sys.argv[3], "w"), indent=1)
