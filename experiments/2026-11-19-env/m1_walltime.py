"""M1: wall-clock time of one match, by map size. starter vs starter, --tle 10.
Serial (1 process) and under load (4 processes at once).
Run: python3 experiments/2026-11-19-env/m1_walltime.py > experiments/2026-11-19-env/m1_walltime.txt
"""
import statistics as st
from _lib import MAPS, run_many

print("# M1 wall time. starter vs starter, --tle 10, seeds 1..4 per map")
for procs in (1, 4):
    print(f"## {procs} process(es) at once")
    jobs = [dict(a="starter", b="starter", mp=m, seed=s, tle=10) for m in MAPS for s in (1, 2, 3, 4)]
    recs = run_many(jobs, procs=procs)
    for m in MAPS:
        w = [r["wall_s"] for r in recs if r["map"] == m]
        print(f"SUMMARY procs={procs} map={m} n={len(w)} wall_s mean={st.mean(w):.2f} min={min(w):.2f} max={max(w):.2f}")
    fails = sum(1 for r in recs if r["exit"] != 0)
    print(f"SUMMARY procs={procs} failed_commands={fails}")
