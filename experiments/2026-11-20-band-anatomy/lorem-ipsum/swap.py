#!/usr/bin/env python3
"""Ring swap: our buildings on the 8 delivery tiles of our core that were removed, the cause (enemy builder attack /
enemy fire / no damage), and whether an enemy building was placed on the same tile afterwards (and how many rounds later).
Also our conveyors/harvesters re-placed on a delivery tile after the first swap. Usage: python3 -I swap.py games.json OUT.json"""
import json, sys
sys.path.insert(0, "/home/user/florent-code-league/tools/replay")
import decode
G = json.load(open(sys.argv[1]))["games"]
res = []
for g in G:
    D = decode.decode(g["replay"], True)
    us, them = g["us"], ("B" if g["us"] == "A" else "A")
    cx, cy = [c for c in D["header"]["cores"] if c["team"] == us][0]["pos"]
    ring = {(cx + i, cy + j) for i in range(-1, 3) for j in range(-1, 3)} - {(cx + i, cy + j) for i in (0, 1) for j in (0, 1)} - {(cx - 1, cy - 1), (cx + 2, cy - 1), (cx - 1, cy + 2), (cx + 2, cy + 2)}
    ev = D["events"]
    att = {(e[0], e[6], e[7]) for e in ev if e[1] == "attack" and e[3] == them}
    fire = {(e[0], e[6], e[7]) for e in ev if e[1] == "fire" and e[2] == them}
    dmg = {(e[0], e[2]) for e in ev if e[1] == "damage"}
    swaps = []
    for e in ev:
        if e[1] == "remove" and e[3] == us and (e[5], e[6]) in ring and e[4] not in ("builder_bot", "core"):
            r, x, y = e[0], e[5], e[6]
            cause = "enemy_builder_attack" if (r, x, y) in att else ("enemy_fire" if (r, x, y) in fire else ("damage_other" if (r, e[2]) in dmg else "no_damage"))
            nxt = next((f for f in ev if f[0] >= r and f[1] == "place" and (f[5], f[6]) == (x, y)), None)
            swaps.append({"r": r, "kind": e[4], "tile": [x, y], "cause": cause,
                          "next_on_tile": None if nxt is None else {"r": nxt[0], "team": "them" if nxt[3] == them else "us", "kind": nxt[4]}})
    our_ring_places = [[e[0], e[4], e[5], e[6]] for e in ev if e[1] == "place" and e[3] == us and (e[5], e[6]) in ring and e[4] != "builder_bot"]
    first_enemy_ring = next((e[0] for e in ev if e[1] == "place" and e[3] == them and (e[5], e[6]) in ring), None)
    res.append({"id": g["id"], "W": g["won"], "our_ring_removed": swaps, "our_ring_places": our_ring_places, "first_enemy_ring_place": first_enemy_ring})
    n_swap = sum(1 for s in swaps if s["next_on_tile"] and s["next_on_tile"]["team"] == "them")
    print(g["id"], "W" if g["won"] else "L", "ring_removed", len(swaps), "causes", {c: sum(1 for s in swaps if s["cause"] == c) for c in {s["cause"] for s in swaps}},
          "then_enemy_on_tile", n_swap, "lag", [s["next_on_tile"]["r"] - s["r"] for s in swaps if s["next_on_tile"] and s["next_on_tile"]["team"] == "them"],
          "first_removed", swaps[0]["r"] if swaps else None, "our_ring_places", len(our_ring_places), [p[0] for p in our_ring_places][:12])
json.dump(res, open(sys.argv[2], "w"), indent=1)
