#!/usr/bin/env python3
"""Count the repeated patterns over the selected games (inputs: games.json, anatomy.json, siege_detail.json, losstag/,
graphfeat/). Writes summary.json. Usage: python3 -I summary.py"""
import json
G = json.load(open("games.json"))["games"]
A = {a["id"]: a for a in json.load(open("anatomy.json"))}
S = {s["id"]: s for s in json.load(open("siege_detail.json"))}
L = {g["id"]: json.load(open("losstag/%s.json" % g["id"])) for g in G}
F = {g["id"]: json.load(open("graphfeat/%s.json" % g["id"])) for g in G}
loss = [g["id"] for g in G if not g["won"]]; win = [g["id"] for g in G if g["won"]]
out = {"games": len(G), "losses": len(loss), "wins": len(win), "loss_ids": loss, "win_ids": win}
# P1 sentinel siege
p1 = {}
for i in loss:
    a, s, m = A[i], S[i], L[i]["metrics"]
    p1[i] = {"siege_start": a["siege_start"], "core_dead": a["core_dead"], "rounds_to_death": s["rounds_siege_to_death"],
             "core_first_hit_by": m["sides"]["us"]["core_first_hit"]["by"], "siege_kinds": a["siege_kinds"], "n_siege": s["n_siege"],
             "d_ge4": s["n_at_d_ge4"], "rebuilt_same_tile": s["rebuilt_same_tile"],
             "our_turrets_near_before": len(s["our_turrets_near_before_siege"]),
             "siege_builders": s["enemy_siege_builders"], "siege_builders_killed": s["enemy_siege_builders_killed_before_core"],
             "our_builder_attacks_on_siege": a["response"]["our_builder_attacks_on_siege"],
             "siege_dmg_by": {k: v for k, v in s["siege_dmg_by_our_source"].items() if v},
             "siege_killed": a["response"]["siege_killed"]}
out["P1_sentinel_siege"] = {"per_game": p1,
    "losses_core_killed_by_sentinel_only": sum(1 for i in loss if set(A[i]["siege_kinds"]) == {"sentinel"} and A[i]["core_dead"] is not None),
    "losses_first_hit_by_sentinel": sum(1 for i in loss if p1[i]["core_first_hit_by"] == "sentinel"),
    "sieged_games_with_our_turret_near_core_before_siege": sum(1 for i in S if S[i]["our_turrets_near_before_siege"]),
    "sieged_games": len(S),
    "siege_sentinels_in_losses": sum(p1[i]["n_siege"] for i in loss), "at_d_ge4": sum(p1[i]["d_ge4"] for i in loss),
    "siege_builders_in_losses": sum(p1[i]["siege_builders"] for i in loss), "siege_builders_killed_before_core": sum(p1[i]["siege_builders_killed"] for i in loss),
    "losses_with_rebuild": sum(1 for i in loss if p1[i]["rebuilt_same_tile"]), "rebuilds": sum(p1[i]["rebuilt_same_tile"] for i in loss),
    "our_builder_attacks_on_siege_all_games": sum(A[i]["response"]["our_builder_attacks_on_siege"] for i in A),
    "our_sentinel_dmg_on_siege_all": sum(S[i]["siege_dmg_by_our_source"]["sentinel"] for i in S),
    "rounds_to_death_sorted": sorted(p1[i]["rounds_to_death"] for i in loss)}
# P2 no ammo at siege start
p2 = {i: {"ammo": S[i]["our_ammo_at_start"], "volt_coll": S[i]["our_voltium_collected_at_start"], "their_ammo": S[i]["their_ammo_at_start"],
          "our_first_v_harv": A[i]["harvesters"]["us"]["first_voltium_harvester"], "their_first_v_harv": A[i]["harvesters"]["them"]["first_voltium_harvester"],
          "our_turret_kinds_after": sorted({k for k, _ in S[i]["our_turrets_near_after_siege_start"]})} for i in loss}
out["P2_no_ammo"] = {"per_game": p2, "losses_ammo0": [i for i in loss if p2[i]["ammo"] == 0],
                     "losses_volt_coll0": [i for i in loss if p2[i]["volt_coll"] == 0],
                     "losses_spike_only_defence": [i for i in loss if p2[i]["our_turret_kinds_after"] == ["spike"]]}
# P3 spike cut of our chains near our core, connected harvesters stay at 0
p3 = {}
for i in loss:
    m = L[i]["metrics"]["sides"]["us"]; rows = F[i]["rows"]
    k = sum(m["killed_by_spike"].values()); kr = m["spike_kill_rounds"]
    near_sp = [(x["r"], x["dist_our_core"]) for x in A[i]["e_spikes"] if x["dist_our_core"] <= 4]
    # longest run (rows every 5 rounds) of conn == 0 after the peak, in rounds
    peak_r = max(rows, key=lambda x: x["conn"])["r"]
    best = cur = 0; start = None; best_start = None
    for x in rows:
        if x["r"] > peak_r and x["conn"] == 0:
            if cur == 0: start = x["r"]
            cur += 5
            if cur > best: best, best_start = cur, start
        else: cur = 0
    p3[i] = {"spike_kills": k, "first_kill": kr[0] if kr else None, "max_kills_one_round": max((kr.count(r) for r in set(kr)), default=0),
             "enemy_spikes_d_le4": near_sp, "firsts": {a: b["round"] for a, b in F[i]["firsts"].items() if b},
             "conn_zero_run_rounds": best, "conn_zero_from": best_start, "tags": [t["tag"] for t in L[i]["tags"]]}
out["P3_spike_cut"] = {"per_game": p3,
    "losses_with_spike_kills": [i for i in loss if p3[i]["spike_kills"]],
    "losses_spike_on_top3_cut": [i for i in loss if "spike_on_top3_cut" in p3[i]["firsts"]],
    "losses_enemy_spike_within4_of_our_core": [i for i in loss if p3[i]["enemy_spikes_d_le4"]],
    "losses_conn_zero_ge40": [i for i in loss if p3[i]["conn_zero_run_rounds"] >= 40]}
# P4 strike never placed
out["P4_no_strike"] = {i: L[i]["metrics"]["strike"] for i in loss}
out["P4_counts"] = {"NO_STRIKE": sum(1 for i in loss if "NO_STRIKE" in [t["tag"] for t in L[i]["tags"]]),
                    "go_reached": [i for i in loss if L[i]["metrics"]["strike"]["go"] is not None],
                    "place_reached": [i for i in loss if L[i]["metrics"]["strike"]["place"] is not None]}
# economy context
out["econ_ti_r100"] = {i: (L[i]["metrics"]["sides"]["us"]["ti_collected"]["100"], L[i]["metrics"]["sides"]["them"]["ti_collected"]["100"]) for i in [g["id"] for g in G]}
out["econ_losses_behind_r100"] = sum(1 for i in loss if out["econ_ti_r100"][i][0] < out["econ_ti_r100"][i][1])
# wins
out["wins"] = {i: {"strike": L[i]["metrics"]["strike"], "enemy_core_first_hit": L[i]["metrics"]["enemy_core_first_hit"],
                   "our_core_hp_min": L[i]["metrics"]["sides"]["us"]["core_hp_min"], "end": L[i]["metrics"]["end_round"],
                   "win_condition": L[i]["metrics"]["win_condition"],
                   "ti_final": (L[i]["metrics"]["sides"]["us"]["ti_collected_final"], L[i]["metrics"]["sides"]["them"]["ti_collected_final"]),
                   "siege": {k: S[i][k] for k in ("n_siege", "siege_dmg_by_our_source", "enemy_siege_builders", "enemy_siege_builders_killed_before_core", "our_core_heals_during_siege")} if i in S else None,
                   "our_turrets": [(t["kind"], t["r"], t["dist_own"], t["dist_enemy"]) for t in A[i]["our_turrets"]]} for i in win}
json.dump(out, open("summary.json", "w"), indent=1)
for k, v in out.items():
    if k in ("P1_sentinel_siege", "P2_no_ammo", "P3_spike_cut"):
        print(k, json.dumps({a: b for a, b in v.items() if a != "per_game"}))
        for i, r in v["per_game"].items(): print("   ", i, json.dumps(r))
    else:
        print(k, json.dumps(v))
