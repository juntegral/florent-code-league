"""Extra checks: win flips per pair, enemy spikes near our core and enemy spike heals by version, hc_like target kills.
Usage: python3 -I experiments/2026-11-20-v5b-transfer/extra.py server_games.jsonl local_measured.jsonl"""
import json, sys, statistics as st
from collections import defaultdict
SV = [json.loads(l) for l in open(sys.argv[1])]
LC = [json.loads(l) for l in open(sys.argv[2])]
idx = defaultdict(dict)
for g in SV:
    idx[(g["opponent"], g["map"])][(g["version"], g["run"])] = g
print("win flips (v3 run1, v3 run2 -> v6):")
for k, d in sorted(idx.items()):
    w = [int(d[(3, 1)]["won"]), int(d[(3, 2)]["won"]), int(d[(6, 1)]["won"])]
    if len(set(w)) > 1:
        print("  %-13s %-8s %s  v6 wc=%s end=%d" % (k[0], k[1], w, d[(6, 1)]["win_condition"], d[(6, 1)]["end_round"]))
def per(rs, f):
    return round(st.mean(f(g) for g in rs), 2)
for nm, rs in (("server v3", [g for g in SV if g["version"] == 3]), ("server v6", [g for g in SV if g["version"] == 6]),
               ("local v3", [g for g in LC if g["version"] == 3]), ("local v6", [g for g in LC if g["version"] == 6])):
    T = lambda g: g["spikes"]["them"]
    U = lambda g: g["spikes"]["us"]
    print("%-10s enemy spikes built %.2f, within 4 of our core %.2f, enemy heals on spikes within 4 %.2f, enemy heals total %.2f,"
          " our spikes built %.2f lost %.2f (by enemy spike %.2f), enemy spikes killed by ours %.2f, ratio killed/lost %s,"
          " our builders lost to spikes %.2f, enemy builders lost to our spikes %.2f" % (
        nm, per(rs, lambda g: T(g)["spikes_built"]), per(rs, lambda g: T(g)["spikes_near_enemy_core"]),
        per(rs, lambda g: T(g)["heals_on_own_spike_near_enemy_core"]), per(rs, lambda g: T(g)["heals_total"]),
        per(rs, lambda g: U(g)["spikes_built"]), per(rs, lambda g: sum(U(g)["spikes_lost"].values())),
        per(rs, lambda g: U(g)["spikes_lost"].get("spike", 0)), per(rs, lambda g: U(g)["killed_by_my_spikes"].get("spike", 0)),
        (round(sum(U(g)["killed_by_my_spikes"].get("spike", 0) for g in rs) / max(1, sum(sum(U(g)["spikes_lost"].values()) for g in rs)), 2)),
        per(rs, lambda g: g["builders_lost"]["us"].get("spike", 0)), per(rs, lambda g: U(g)["killed_by_my_spikes"].get("builder_bot", 0))))
