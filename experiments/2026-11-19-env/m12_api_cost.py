"""M12: CPU cost (ct.get_cpu_time_elapsed, microseconds) of per-turn sensing and of a full-grid
breadth-first search, on a 12x12, a 20x20 and a 30x30 map. bots/_probe/bench.py, --tle 10,
one process at a time. Gives the budget numbers for the bot design (10 ms per unit per round).
Run: python3 experiments/2026-11-19-env/m12_api_cost.py > experiments/2026-11-19-env/m12_api_cost.txt
"""
import json
import re
from _lib import run_one

B = "bots/_probe/bench.py"
out = {}
for mp in ("dev_open12", "dev_big20", "gen_my_30x30"):
    r = run_one(B, B, mp, 1, tle=10)
    print("$ " + r["cmd"])
    for ln in r.get("lab", []):
        print("LAB " + ln)
    print(json.dumps(r["result"]) + f"   # wall {r['wall_s']} s")
    if r["exit"] != 0 or r.get("tracebacks"):
        print(f"EXIT {r['exit']}")
    for kind in ("bfs_dict", "bfs_flat"):
        v = [int(m.group(1)) for ln in r.get("lab", []) for m in [re.search(kind + r" .*cost=(\d+)us", ln)] if m]
        print(f"SUMMARY map={mp} {kind} full-grid cost us: max={max(v)} min={min(v)} n={len(v)}")
        out[f"{mp}:{kind}"] = {"max_us": max(v), "min_us": min(v)}
    for key in ("env_all", "building_id_all", "bot_id_all", "read_store x16", "can_move x4", "can_build x8", "get_nearby_tiles"):
        v = [int(m.group(1)) for ln in r.get("lab", []) for m in [re.search(re.escape(key) + r"=(\d+)us", ln)] if m]
        if v:
            print(f"SUMMARY map={mp} {key} us: max={max(v)} min={min(v)} n={len(v)}")
            out[f"{mp}:{key}"] = {"max_us": max(v), "min_us": min(v)}
json.dump(out, open(__file__.replace(".py", ".json"), "w"), indent=1, sort_keys=True)
