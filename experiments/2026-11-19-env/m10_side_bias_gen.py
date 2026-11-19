"""M10: side bias and game-to-game noise of starter-vs-starter on the 26 generated maps.

26 maps x seeds 1..4, --tle 10, 4 processes at once. Reported by symmetry and overall, plus the
between-map spread of the A-side win rate (is the bias a property of some maps or of all?).
Run: python3 experiments/2026-11-19-env/m10_side_bias_gen.py > experiments/2026-11-19-env/m10_side_bias_gen.txt
"""
import json
import os
import statistics as st
from _lib import ROOT, run_many
from m3_side_bias import wilson  # noqa: F401  (m3 guards its main body below)

man = json.load(open(os.path.join(ROOT, "tools/mapgen/gen_dev_set.manifest.json")))
SEEDS = [1, 2, 3, 4]
jobs = [dict(a="starter", b="starter", mp=m["name"], seed=s, tle=10) for m in man for s in SEEDS]
print(f"# M10 side bias on generated maps. starter vs starter, --tle 10, {len(man)} maps x seeds {SEEDS}")
recs = run_many(jobs, procs=4)
sym = {m["name"]: m["sym"] for m in man}
out = {}
for grp in ("rot", "mx", "my", "ALL"):
    rs = [r["result"] for r in recs if r["result"] and (grp == "ALL" or sym[r["map"]] == grp)]
    n = len(rs)
    a = sum(1 for x in rs if x["winner"] == "A")
    lo, hi = wilson(a, n)
    cond = {}
    for x in rs:
        cond[x["win_condition"]] = cond.get(x["win_condition"], 0) + 1
    print(f"SUMMARY sym={grp} n={n} A_wins={a} A_rate={a / n:.3f} wilson95=[{lo:.3f},{hi:.3f}] win_conditions={json.dumps(cond, sort_keys=True)}")
    out[grp] = {"n": n, "A_wins": a, "A_rate": a / n, "wilson95": [lo, hi], "win_conditions": cond}
per_map = {}
for r in recs:
    if r["result"]:
        per_map.setdefault(r["map"], []).append(1 if r["result"]["winner"] == "A" else 0)
hist = {}
for m, v in per_map.items():
    hist[sum(v)] = hist.get(sum(v), 0) + 1
print(f"SUMMARY maps by number of A wins out of {len(SEEDS)}: {json.dumps(dict(sorted(hist.items())))}")
print("SUMMARY per map A wins: " + json.dumps({m: sum(v) for m, v in sorted(per_map.items())}))
walls = [r["wall_s"] for r in recs]
print(f"SUMMARY wall_s per game mean={st.mean(walls):.2f} max={max(walls):.2f} -> {4 / st.mean(walls) * 60:.1f} games/minute at 4 processes")
fails = sum(1 for r in recs if r["exit"] != 0)
print(f"SUMMARY failed_commands={fails}")
out["hist_A_wins_per_map"] = hist
out["failed_commands"] = fails
json.dump(out, open(__file__.replace(".py", ".json"), "w"), indent=1, sort_keys=True)
