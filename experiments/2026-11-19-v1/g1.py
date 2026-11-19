"""G1 of docs/design-v0.md (ba-3): v1 vs bots/starter on the 10 confirm maps x 3 seeds x both sides = 60 games, --tle 10.
v1 is bots/v1/c_report.py (main.py's settings plus debug.report, which only prints per-unit CPU/error counters).
usage: python3 experiments/2026-11-19-v1/g1.py SEED0 [OUT]   (seeds SEED0..SEED0+2)"""
import json
import sys
from collections import defaultdict

from _lib import SPLIT, run_many, show

s0 = int(sys.argv[1]) if len(sys.argv) > 1 else 2900
seeds = [s0, s0 + 1, s0 + 2]
V1 = "bots/v1/c_report.py"
ST = "bots/starter"
maps = SPLIT["confirm"]
jobs = []
for m in maps:
    for s in seeds:
        jobs.append(dict(a=V1, b=ST, mp=m, seed=s))
        jobs.append(dict(a=ST, b=V1, mp=m, seed=s))
recs = run_many(jobs, procs=4)
tab = defaultdict(lambda: {"w": 0, "l": 0, "how": defaultdict(int)})
tot_err = tot_tb = tot_int = tot_over5 = tot_failed = 0
mx = {"core": 0, "builder_bot": 0}
for r in recs:
    show(r)
    me = "A" if r["a"] == V1 else "B"
    win = (r["result"] or {}).get("winner")
    t = tab[r["map"]]
    if win == me:
        t["w"] += 1
    else:
        t["l"] += 1
    t["how"][(r["result"] or {}).get("win_condition", "?") + (":v1won" if win == me else ":v1lost")] += 1
    tot_tb += r["tracebacks"]
    tot_failed += 1 if r["exit"] != 0 else 0
    for k, v in r.get("v1", {}).items():
        if k.startswith(me + ":"):
            tot_err += v["errors"]
            tot_over5 += v["over5"]
            tot_int += v["interrupted"]
            mx[k.split(":")[1]] = max(mx[k.split(":")[1]], v["max_us"])
print(f"## G1 table, seeds {seeds}, v1 vs starter (v1 wins / losses per map, 6 games each)")
W = L = 0
for m in maps:
    t = tab[m]
    W += t["w"]
    L += t["l"]
    print(f"{m:22s} wins={t['w']} losses={t['l']}  ended: " + ", ".join(f"{k}={v}" for k, v in sorted(t["how"].items())))
print(f"SUMMARY G1 games={len(recs)} v1_wins={W} v1_losses={L} winrate={W / len(recs):.3f}")
print(f"SUMMARY G1 exceptions(errors)={tot_err} tracebacks={tot_tb} interrupted_turns={tot_int} turns_over_5ms={tot_over5} failed_commands={tot_failed}")
print(f"SUMMARY G1 max_cpu_us core={mx['core']} builder={mx['builder_bot']}")
print(f"SUMMARY G1 pass={L <= 2 and tot_err == 0 and tot_tb == 0 and tot_int == 0}")
json.dump({"seeds": seeds, "wins": W, "losses": L, "errors": tot_err, "tracebacks": tot_tb, "interrupted": tot_int, "max_us": mx,
           "per_map": {m: {"w": tab[m]["w"], "l": tab[m]["l"]} for m in maps}}, open(f"experiments/2026-11-19-v1/g1_{s0}.json", "w"), indent=1)
