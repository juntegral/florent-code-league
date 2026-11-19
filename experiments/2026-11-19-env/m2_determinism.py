"""M2: is a match with the same map and --seed repeatable? If not, why?

Cells (each: 3 dev maps, 4 processes at once):
  starter        tle 10  seed 1  x5   the smoke-test observation, repeated
  starter        tle 0   seed 1  x5   removes the time limit -> is the limit the cause?
  probe seeded   tle 0   seed 1  x5   removes the starter's unseeded `random` -> is that the cause?
  probe seeded   tle 10  seed 1  x5   seeded bot under the time limit (interruptions are counted)
  probe seeded   tle 10  seed 2  x2   does --seed change a game between deterministic bots?
"probe seeded" = bots/_probe with PROBE_SEED=7 PROBE_CPU=1 (starter behaviour, per-unit seeded rng).
Run: python3 experiments/2026-11-19-env/m2_determinism.py > experiments/2026-11-19-env/m2_determinism.txt
"""
import json
from _lib import MAPS, key, run_many

PE = {"PROBE_SEED": "7", "PROBE_CPU": "1"}
cells = [
    ("starter_tle10_seed1", "starter", 10, 1, 5, None),
    ("starter_tle0_seed1", "starter", 0, 1, 5, None),
    ("seeded_tle0_seed1", "_probe", 0, 1, 5, PE),
    ("seeded_tle10_seed1", "_probe", 10, 1, 5, PE),
    ("seeded_tle10_seed2", "_probe", 10, 2, 2, PE),
]
jobs = []
for name, bot, tle, seed, reps, env in cells:
    for m in MAPS:
        for i in range(reps):
            jobs.append(dict(a=bot, b=bot, mp=m, seed=seed, tle=tle, env=env, tag=f"{name} rep{i}"))
print("# M2 determinism. 4 processes at once. PROBE_SEED=7 PROBE_CPU=1 for the _probe cells")
recs = run_many(jobs, procs=4)
print("## summary: distinct results per cell and map")
for name, bot, tle, seed, reps, env in cells:
    for m in MAPS:
        rs = [r for r in recs if r["tag"].startswith(name + " ") and r["map"] == m]
        distinct = len({key(r["result"]) for r in rs})
        winners = "".join((r["result"] or {}).get("winner") or "-" for r in rs)
        coll = [((r["result"] or {}).get("a_titanium_collected"), (r["result"] or {}).get("b_titanium_collected")) for r in rs]
        intr = sum(v["interrupted"] for r in rs for v in r.get("probe", {}).values())
        over8 = sum(v["over8"] for r in rs for v in r.get("probe", {}).values())
        extra = f" interrupted_turns={intr} turns_over_8ms={over8}" if env else ""
        print(f"SUMMARY cell={name} map={m} runs={len(rs)} distinct_results={distinct} winners={winners} collected(A,B)={coll}{extra}")
print("SUMMARY failed_commands=%d" % sum(1 for r in recs if r["exit"] != 0))
