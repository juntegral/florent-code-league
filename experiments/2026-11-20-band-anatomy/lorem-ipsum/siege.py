#!/usr/bin/env python3
"""Siege on our core (enemy turrets that fired at our core tiles): first siege placement, first shot, core death,
our ammo and our alive gunners/sentinels at the first shot, our fire at siege turrets, siege turrets we destroyed.
Usage: python3 -I siege.py games.json anatomy2.json OUT.json"""
import json, sys
sys.path.insert(0, "/home/user/florent-code-league/tools/replay")
import decode
G = {g["id"]: g for g in json.load(open(sys.argv[1]))["games"]}
A = json.load(open(sys.argv[2]))
res = []
for a in A:
    if not a["siege_on_us"]: continue
    g = G[a["id"]]; D = decode.decode(g["replay"], True); R = D["rounds"]; us = g["us"]
    s0 = a["siege_on_us"]
    born = min(s["born"] for s in s0 if s["born"] is not None); shot = min(s["first_shot"] for s in s0)
    alive = lambda r, k: sum(1 for l in D["lifetimes"] if l["team"] == us and l["kind"] == k and l["born"] <= r and (l["died"] is None or l["died"] > r))
    row = {"id": a["id"], "W": a["W"], "siege_turrets": len(s0), "kinds": sorted({s["kind"] for s in s0}), "d_core": sorted({s["d_core"] for s in s0}),
           "first_siege_born": born, "first_shot": shot, "our_core_dead": a["our_core_dead"],
           "rounds_shot_to_death": None if a["our_core_dead"] is None else a["our_core_dead"] - shot,
           "our_ammo_at_first_shot": R[shot][us]["ammo"], "our_voltium_collected_at_first_shot": R[shot][us]["voltium_collected"],
           "our_gunners_alive": alive(shot, "gunner"), "our_sentinels_alive": alive(shot, "sentinel"), "our_spikes_alive": alive(shot, "spike"),
           "our_fire_at_siege": a["response_us"]["fire"], "our_builder_attacks_at_siege": a["response_us"]["builder_attacks"],
           "siege_destroyed_before_core": sum(1 for s in s0 if s["died"] is not None and (a["our_core_dead"] is None or s["died"] < a["our_core_dead"])),
           "shots_on_core": sum(s["shots"] for s in s0)}
    res.append(row); print(json.dumps(row))
json.dump(res, open(sys.argv[3], "w"), indent=1)
