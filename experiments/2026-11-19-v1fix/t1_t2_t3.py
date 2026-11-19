"""T1 (validator), T2 (exceptions), T3 (CPU) of docs/design-v0.md (la-7).
v1 (bots/v1/c_report.py = main.py settings + debug.report) vs bots/starter on all 29 dev maps, seed 1, --tle 10, 4 at once.
T1 is the same runs: the engine validates every .py file of bots/v1 before a match starts, so a run with exit 0 passed it;
one extra run `fcode run bots/v1 bots/v1` (the folder itself, main.py) is printed as well.
Copy of experiments/2026-11-19-v1/t1_t2_t3.py (same runs) after the comms fix; imports _lib from that folder.
Run: python3 experiments/2026-11-19-v1fix/t1_t2_t3.py > experiments/2026-11-19-v1fix/t1_t2_t3.txt"""
import glob
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "2026-11-19-v1"))

from _lib import ROOT, run_many, run_one, show

maps = sorted("dev/" + os.path.basename(p)[:-6] for p in glob.glob(os.path.join(ROOT, "maps", "dev", "*.map26")))
print(f"# T1-T3: {len(maps)} dev maps, v1 vs starter, seed 1")
r = run_one("bots/v1", "bots/v1", "dev/dev_open12", 1)
print("## T1 folder run (main.py both sides)")
show(r)
print(f"T1 validator_ok={r['exit'] == 0} tracebacks={r['tracebacks']}")
print("## T2/T3 runs")
recs = run_many([dict(a="bots/v1/c_report.py", b="bots/starter", mp=m, seed=1) for m in maps], procs=4)
tb = errs = 0
mx = {"core": 0, "builder_bot": 0}
over5 = interrupted = failed = 0
wins = 0
for r in recs:
    show(r)
    tb += r["tracebacks"]
    failed += 1 if r["exit"] != 0 else 0
    wins += 1 if (r["result"] or {}).get("winner") == "A" else 0
    for k, v in r.get("v1", {}).items():
        if k.startswith("A:"):
            errs += v["errors"]
            over5 += v["over5"]
            interrupted += v["interrupted"]
            t = k.split(":")[1]
            mx[t] = max(mx.get(t, 0), v["max_us"])
print(f"SUMMARY T2 tracebacks={tb} errors_sum={errs} failed_commands={failed}")
print(f"SUMMARY T3 max_cpu_us_core={mx['core']} max_cpu_us_builder={mx['builder_bot']} turns_over_5ms={over5} interrupted={interrupted}")
print(f"SUMMARY info v1 wins={wins}/{len(recs)}")
json.dump({"tracebacks": tb, "errors": errs, "max_us": mx, "over5": over5, "interrupted": interrupted, "wins": wins}, open(__file__.replace(".py", ".json"), "w"), indent=1)
