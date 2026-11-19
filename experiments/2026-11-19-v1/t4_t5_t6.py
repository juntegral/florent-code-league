"""T4 (determinism), T5 (seed sensitivity), T6 (function) of docs/design-v0.md (la-7).
T4: v1 vs v1 (bots/v1, main.py both sides), the same map and seed twice, 3 maps: result JSON equal.
T5: v1 vs v1 on dev/gen_rot_16x16 (a select-phase map), seeds 1..12: number of different results.
T6: dev/dev_open12, v1 vs bots/_probe/bench.py (does almost nothing): v1's collected titanium >= 6000.
Run: python3 experiments/2026-11-19-v1/t4_t5_t6.py > experiments/2026-11-19-v1/t4_t5_t6.txt"""
import json

from _lib import run_many, show

print("## T4")
maps = ["dev/dev_open12", "dev/gen_mx_12x12", "dev/gen_rot_24x14"]
jobs = [dict(a="bots/v1", b="bots/v1", mp=m, seed=3) for m in maps for _ in (0, 1)]
recs = run_many(jobs, procs=4)
same = 0
for k, m in enumerate(maps):
    a, b = recs[2 * k], recs[2 * k + 1]
    show(a)
    show(b)
    eq = json.dumps(a["result"], sort_keys=True) == json.dumps(b["result"], sort_keys=True)
    same += eq
    print(f"T4 map={m} equal={eq}")
print(f"SUMMARY T4 equal={same}/{len(maps)}")
print("## T5")
recs = run_many([dict(a="bots/v1", b="bots/v1", mp="dev/gen_rot_16x16", seed=s) for s in range(1, 13)], procs=4)
keys = set()
for r in recs:
    show(r)
    keys.add(json.dumps(r["result"], sort_keys=True))
print(f"SUMMARY T5 distinct_results={len(keys)} of {len(recs)} seeds (map dev/gen_rot_16x16)")
print("## T6")
r = run_many([dict(a="bots/v1", b="bots/_probe/bench.py", mp="dev/dev_open12", seed=1)], procs=1)[0]
show(r)
col = r["result"]["a_titanium_collected"]
print(f"SUMMARY T6 a_titanium_collected={col} pass={col >= 6000}")
