"""M7: how much does --seed change a game between deterministic bots?

bots/_probe with PROBE_SEED=7 on both sides (starter behaviour, bot randomness fixed, so the only
thing that differs between runs is the engine's --seed), seeds 1..12, 3 dev maps, --tle 10.
If few distinct outcomes come out, extra seeds add little information for a deterministic bot
and the variety has to come from maps (or from bot randomness tied to the seed).
Run: python3 experiments/2026-11-19-env/m7_seed_effect.py > experiments/2026-11-19-env/m7_seed_effect.txt
"""
import json
from _lib import MAPS, key, run_many

SEEDS = list(range(1, 13))
jobs = [dict(a="_probe", b="_probe", mp=m, seed=s, tle=10, env={"PROBE_SEED": "7"}) for m in MAPS for s in SEEDS]
print("# M7 seed effect. _probe vs _probe, PROBE_SEED=7, --tle 10, 4 processes at once")
recs = run_many(jobs, procs=4, echo=False)
for r in recs:
    print("$ PROBE_SEED=7 " + r["cmd"])
    print(json.dumps(r["result"]) + f"   # wall {r['wall_s']} s")
    if r["exit"] != 0:
        print(f"EXIT {r['exit']}")
out = {}
for m in MAPS:
    rs = [r for r in recs if r["map"] == m]
    groups = {}
    for r in rs:
        groups.setdefault(key(r["result"]), []).append(r["seed"])
    winners = "".join(r["result"]["winner"] for r in rs)
    print(f"SUMMARY map={m} seeds={len(rs)} distinct_results={len(groups)} winners_by_seed={winners} "
          f"seed_groups={sorted(groups.values())}")
    out[m] = {"seeds": len(rs), "distinct": len(groups), "winners": winners, "groups": sorted(groups.values())}
print(f"SUMMARY failed_commands={sum(1 for r in recs if r['exit'] != 0)}")
json.dump(out, open(__file__.replace(".py", ".json"), "w"), indent=1, sort_keys=True)
