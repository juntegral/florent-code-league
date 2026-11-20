#!/usr/bin/env python3
"""Second pass: chain-cut timeline, our repair, our builder fights, sieges (enemy turrets that shot our core) and our
sieges on their core. Counts from decode.py events.
Usage: python3 -I anatomy2.py games.json OUT.json"""
import json, sys
sys.path.insert(0, "/home/user/florent-code-league/tools/replay")
import decode

def cheb(x, y, cx, cy):
    dx = max(cx - x, 0, x - (cx + 1)); dy = max(cy - y, 0, y - (cy + 1)); return max(dx, dy)

def analyse(g):
    D = decode.decode(g["replay"], True)
    us, them = g["us"], ("B" if g["us"] == "A" else "A")
    cores = {c["team"]: c for c in D["header"]["cores"]}
    cx, cy = cores[us]["pos"]; ex, ey = cores[them]["pos"]
    ev = D["events"]; R = D["rounds"]; T = len(R)
    L = D["lifetimes"]; life = {l["id"]: l for l in L}
    ent_at = {}
    for l in L:
        ent_at.setdefault((l["x"], l["y"]), []).append(l)
    def who_at(x, y, r):
        for l in ent_at.get((x, y), []):
            if l["kind"] != "builder_bot" and l["born"] <= r and (l["died"] is None or l["died"] >= r): return l
        return None
    def bot_at(x, y, r, team):
        for l in L:
            if l["kind"] != "builder_bot" or l["team"] != team or l["born"] > r or (l["died"] is not None and l["died"] < r): continue
            px, py = l["x"], l["y"]
            for pr, qx, qy in l.get("path", []):
                if pr <= r: px, py = qx, qy
                else: break
            if (px, py) == (x, y): return l
        return None
    # enemy builder attacks: target kind (ours)
    e_att = {}
    first_e_att_conv = None
    for e in ev:
        if e[1] == "attack" and e[3] == them:
            t = who_at(e[6], e[7], e[0])
            k = (t["kind"] if t and t["team"] == us else ("their_" + t["kind"] if t else "none_or_bot"))
            e_att[k] = e_att.get(k, 0) + 1
            if k == "conveyor" and first_e_att_conv is None: first_e_att_conv = e[0]
    # our builder attacks: target kind
    o_att = {}; o_att_first = {}
    for e in ev:
        if e[1] == "attack" and e[3] == us:
            t = who_at(e[6], e[7], e[0])
            if t is None:
                b = bot_at(e[6], e[7], e[0], them)
                k = "enemy_builder" if b else "none"
            else:
                k = ("their_" if t["team"] == them else "own_") + t["kind"]
            o_att[k] = o_att.get(k, 0) + 1; o_att_first.setdefault(k, e[0])
    # enemy builders killed (removed after damage) and by what
    eb_dead = [e for e in ev if e[1] == "remove" and e[3] == them and e[4] == "builder_bot"]
    # our conveyors: placements before / after first removal by enemy
    oconv_place = [e[0] for e in ev if e[1] == "place" and e[3] == us and e[4] in ("conveyor", "splitter")]
    oconv_rm = [e[0] for e in ev if e[1] == "remove" and e[3] == us and e[4] in ("conveyor", "splitter")]
    first_rm = oconv_rm[0] if oconv_rm else None
    place_after = sum(1 for r in oconv_place if first_rm is not None and r > first_rm)
    oharv_place = [e[0] for e in ev if e[1] == "place" and e[3] == us and e[4] == "harvester"]
    # titanium stock and builders
    snap = {r: {"ti": R[r][us]["titanium"], "ti_coll": R[r][us]["titanium_collected"], "bots": R[r][us]["kinds"].get("builder_bot", 0),
                "conv": R[r][us]["kinds"].get("conveyor", 0) + R[r][us]["kinds"].get("splitter", 0), "harv": R[r][us]["kinds"].get("harvester", 0),
                "them_bots": R[r][them]["kinds"].get("builder_bot", 0), "them_ti": R[r][them]["titanium"]}
            for r in (10, 20, 30, 40, 50, 75, 100, 150, 200, 300, 500, 999) if r < T}
    # build actions by our builders per window (activity)
    ob_build = {}
    for e in ev:
        if e[1] == "build_action" and e[3] == us:
            w = (e[0] // 50) * 50; ob_build[w] = ob_build.get(w, 0) + 1
    # siege on our core: enemy turrets that shot our core
    ctiles = {(cx + i, cy + j) for i in (0, 1) for j in (0, 1)}
    etiles = {(ex + i, ey + j) for i in (0, 1) for j in (0, 1)}
    def siege_of(tiles, shooter, victim_core_xy):
        S = {}
        for e in ev:
            if e[1] == "fire" and e[2] == shooter and (e[6], e[7]) in tiles:
                s = S.setdefault((e[4], e[5]), {"kind": e[3], "x": e[4], "y": e[5], "first_shot": e[0], "shots": 0,
                                                 "d_core": cheb(e[4], e[5], *victim_core_xy)})
                s["shots"] += 1
        for s in S.values():
            t = who_at(s["x"], s["y"], s["first_shot"])
            s["born"] = t["born"] if t else None; s["died"] = t["died"] if t else None; s["id"] = t["id"] if t else None
        return sorted(S.values(), key=lambda s: s["first_shot"])
    siege_us = siege_of(ctiles, them, (cx, cy))
    siege_them = siege_of(etiles, us, (ex, ey))
    # our response to enemy siege turrets: our fire / attacks at their tiles while alive
    def response(siege, shooter):
        n_fire = n_att = 0
        for s in siege:
            for e in ev:
                if e[1] == "fire" and e[2] == shooter and (e[6], e[7]) == (s["x"], s["y"]) and s["born"] is not None and e[0] >= s["born"] and (s["died"] is None or e[0] <= s["died"]): n_fire += 1
                if e[1] == "attack" and e[3] == shooter and (e[6], e[7]) == (s["x"], s["y"]) and s["born"] is not None and e[0] >= s["born"] and (s["died"] is None or e[0] <= s["died"]): n_att += 1
        return {"fire": n_fire, "builder_attacks": n_att}
    resp_us = response(siege_us, us); resp_them = response(siege_them, them)
    # who built the enemy siege turret: the builder's path - where it was 20 rounds earlier
    # enemy turrets near our core (<=5) by round
    eturr_near = [[e[0], e[4], e[5], e[6], cheb(e[5], e[6], cx, cy)] for e in ev if e[1] == "place" and e[3] == them and e[4] in decode.TURRETS and cheb(e[5], e[6], cx, cy) <= 5]
    oturr_near_them = [[e[0], e[4], e[5], e[6], cheb(e[5], e[6], ex, ey)] for e in ev if e[1] == "place" and e[3] == us and e[4] in decode.TURRETS and cheb(e[5], e[6], ex, ey) <= 5]
    oturr_all = [[e[0], e[4], cheb(e[5], e[6], cx, cy), cheb(e[5], e[6], ex, ey)] for e in ev if e[1] == "place" and e[3] == us and e[4] in decode.TURRETS]
    # core death round
    core_dead = next((e[0] for e in ev if e[1] == "remove" and e[4] == "core" and e[3] == us), None)
    ecore_dead = next((e[0] for e in ev if e[1] == "remove" and e[4] == "core" and e[3] == them), None)
    return dict(id=g["id"], W=g["won"], T=T, map=g["map"], enemy_builder_attacks_by_target=e_att, first_enemy_attack_on_conveyor=first_e_att_conv,
                our_builder_attacks_by_target=o_att, our_builder_attacks_first=o_att_first, enemy_builders_removed=len(eb_dead),
                our_conv_placed=len(oconv_place), our_conv_removed=len(oconv_rm), first_conv_removed=first_rm,
                our_conv_placed_after_first_removal=place_after, our_harv_place_rounds=oharv_place[:12],
                snap=snap, our_build_actions_per_50=ob_build,
                siege_on_us=siege_us, response_us=resp_us, siege_on_them=siege_them, response_them=resp_them,
                enemy_turrets_within5_ourcore=eturr_near, our_turrets_within5_theircore=oturr_near_them, our_turrets=oturr_all,
                our_core_dead=core_dead, their_core_dead=ecore_dead)

G = json.load(open(sys.argv[1]))["games"]
res = [analyse(g) for g in G]
for a in res: print(json.dumps(a))
json.dump(res, open(sys.argv[2], "w"), indent=1)
