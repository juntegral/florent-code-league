"""Winner minus loser in top-7 vs top-7 games of the current versions (sides.jsonl, non-oresund), early metrics only
(measured by r200, before most games are decided: median end of core kills r269-r601, killers_table.txt).
Usage: python3 -I experiments/2026-11-29-top7-study/paired_sides.py"""
import collections
import json
import os
import statistics

HERE = os.path.dirname(os.path.abspath(__file__))
g = collections.defaultdict(dict)
for l in open(os.path.join(HERE, "sides.jsonl")):
    r = json.loads(l)
    if r["map"] != "oresund" and r["team"] != "us" and r["opp"] != "us":
        g[r["gid"]][r["seat"]] = r
M = {
    "connTi_r50": lambda r: r["flow"]["50"]["conn_ti"], "connTi_r100": lambda r: r["flow"]["100"]["conn_ti"],
    "connTi_r150": lambda r: (r["flow"]["150"] or {}).get("conn_ti"), "connTi_r200": lambda r: (r["flow"]["200"] or {}).get("conn_ti"),
    "Ti_coll_r100": lambda r: r["ti_coll_at"]["100"], "Ti_coll_r200": lambda r: r["ti_coll_at"]["200"],
    "siege_spikes_by200": lambda r: r["spike_class_by200"].get("enemy_core", 0),
    "spikes_on_enemy_lines_by200": lambda r: r["spike_class_by200"].get("on_enemy", 0),
    "own_core_spikes_by200": lambda r: r["spike_class_by200"].get("own_core", 0),
    "spikes_by200": lambda r: r["spikes_by"]["200"], "kills_belt_r150": lambda r: sum(v for k, v in r["kills150"].items() if k.endswith("belt")),
    "first_V_harv_r(None=999)": lambda r: r["first_v_harv_r"] if r["first_v_harv_r"] is not None else 999,
    "bots_r50": lambda r: r["bots_at"]["50"], "bank_r100": lambda r: r["ti_bank_at"]["100"],
    "first_bot_enemy_half_r": lambda r: r["first_bot_enemy_half_r"] if r["first_bot_enemy_half_r"] is not None else 999,
}
res = collections.defaultdict(list)
n = 0
for gid, ss in g.items():
    if len(ss) != 2:
        continue
    w = [s for s in ss.values() if s["won"]]
    lo = [s for s in ss.values() if not s["won"]]
    if len(w) != 1 or len(lo) != 1:
        continue
    n += 1
    for k, f in M.items():
        a, b = f(w[0]), f(lo[0])
        if a is not None and b is not None:
            res[k].append(a - b)
print("top-vs-top games with both sides decoded: %d" % n)
for k, L in res.items():
    print("  %-28s win>lose %3d  win<lose %3d  tie %3d  median diff %g" % (k, sum(1 for x in L if x > 0), sum(1 for x in L if x < 0),
                                                                          sum(1 for x in L if x == 0), statistics.median(L)))
