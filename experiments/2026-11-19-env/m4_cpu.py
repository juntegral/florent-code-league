"""M4: does the starter bot fit in 10 ms per unit per round on this machine?

bots/_probe with PROBE_CPU=1 (starter behaviour; records ct.get_cpu_time_elapsed() at the end
of every run() and counts runs that did not reach their end). 3 dev maps x 4 seeds, --tle 10,
once with 1 process at a time and once with 4 at once (the load a race will run under).
Run: python3 experiments/2026-11-19-env/m4_cpu.py > experiments/2026-11-19-env/m4_cpu.txt
"""
import json
from _lib import MAPS, run_many

print("# M4 CPU per unit turn. _probe vs _probe, PROBE_CPU=1, --tle 10, seeds 1..4")
out = {}
for procs in (1, 4):
    print(f"## {procs} process(es) at once")
    jobs = [dict(a="_probe", b="_probe", mp=m, seed=s, tle=10, env={"PROBE_CPU": "1"}) for m in MAPS for s in (1, 2, 3, 4)]
    recs = run_many(jobs, procs=procs, echo=False)
    for r in recs:
        print("$ PROBE_CPU=1 " + r["cmd"])
        print(json.dumps(r["result"]) + f"   # wall {r['wall_s']} s")
        if r["exit"] != 0:
            print(f"EXIT {r['exit']}")
    agg = {}
    for r in recs:
        for k, v in r.get("probe", {}).items():
            typ = k.split(":")[1]
            for key in ((r["map"], typ), ("ALL", typ)):
                o = agg.setdefault(key, {"units": 0, "n": 0, "sum_us": 0, "max_us": 0, "over5": 0, "over8": 0, "over10": 0, "interrupted": 0})
                for f in ("units", "n", "sum_us", "over5", "over8", "over10", "interrupted"):
                    o[f] += v[f]
                o["max_us"] = max(o["max_us"], v["max_us"])
    for (m, typ), o in sorted(agg.items()):
        mean = o["sum_us"] / o["n"] if o["n"] else 0
        print(f"SUMMARY procs={procs} map={m} type={typ} units={o['units']} turns={o['n']} mean_us={mean:.0f} max_us={o['max_us']} "
              f"over5ms={o['over5']} over8ms={o['over8']} over10ms={o['over10']} interrupted={o['interrupted']}")
        out[f"{procs}:{m}:{typ}"] = dict(o, mean_us=mean)
    print(f"SUMMARY procs={procs} failed_commands={sum(1 for r in recs if r['exit'] != 0)}")
json.dump(out, open(__file__.replace(".py", ".json"), "w"), indent=1, sort_keys=True)
