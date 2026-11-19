"""M9: the 26 generated dev maps (tools/mapgen/gen_dev_set.py) load and play.

One starter-vs-starter game per map, --seed 1, --tle 10, 4 processes at once. Also checks that the
engine's map size and core positions agree with the generator's manifest (bots/_probe/lab.py with
LAB=misc prints the core position on round 0; that game is cut short by nothing, so only the
first lines are used).
Run: python3 experiments/2026-11-19-env/m9_new_maps.py > experiments/2026-11-19-env/m9_new_maps.txt
"""
import json
import os
import re
import statistics as st
import _lib
from _lib import ROOT, run_many

man = json.load(open(os.path.join(ROOT, "tools/mapgen/gen_dev_set.manifest.json")))
names = [m["name"] for m in man]
print(f"# M9 generated maps: {len(names)}")
recs = run_many([dict(a="starter", b="starter", mp=n, seed=1, tle=10) for n in names], procs=4)
bad = [r for r in recs if r["exit"] != 0 or not r["result"] or "error" in r["result"]]
print(f"SUMMARY starter games: {len(recs)} failed={len(bad)} wall_s mean={st.mean(r['wall_s'] for r in recs):.2f} max={max(r['wall_s'] for r in recs):.2f}")
by_area = sorted((m["w"] * m["h"], r["wall_s"], m["name"]) for m, r in zip(man, recs))
print("SUMMARY wall_s by map area (area, wall_s, map): " + json.dumps(by_area))
labs = run_many([dict(a="bots/_probe/lab.py", b="bots/_probe/lab.py", mp=n, seed=1, tle=10, env={"LAB": "misc"}) for n in names],
                procs=4, echo=False)
mismatch = 0
for m, r in zip(man, labs):
    pos = {}
    for ln in r.get("lab", []):
        mm = re.match(r"r=0 (A|B) core .*pos=Position\(x=(\d+), y=(\d+)\)", ln)
        if mm:
            pos[mm.group(1)] = (int(mm.group(2)), int(mm.group(3)))
    w, h, (cx, cy) = m["w"], m["h"], m["core_a"]
    exp_b = {"rot": (w - 2 - cx, h - 2 - cy), "mx": (w - 2 - cx, cy), "my": (cx, h - 2 - cy)}[m["sym"]]
    ok = pos.get("A") == (cx, cy) and pos.get("B") == exp_b
    mismatch += 0 if ok else 1
    print(f"CORES {m['name']} sym={m['sym']} engine A={pos.get('A')} B={pos.get('B')} manifest A={(cx, cy)} expected B={exp_b} ok={ok}")
print(f"SUMMARY core position mismatches={mismatch} of {len(man)}")
print(f"SUMMARY failed_commands={len(bad) + sum(1 for r in labs if r['exit'] != 0)}")
