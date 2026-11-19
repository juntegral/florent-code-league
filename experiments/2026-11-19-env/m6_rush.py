"""M6: can builder bots alone destroy the starter bot's core, and how fast?

bots/_probe/rush.py (RUSH_K bots, nothing else) against the starter, both sides, 3 dev maps,
K in {4, 6}, seeds 1..4, --tle 10, 4 processes at once. Also reports the rush bot's largest CPU
time per turn (its navigation is a breadth-first search over remembered tiles every turn).
Run: python3 experiments/2026-11-19-env/m6_rush.py > experiments/2026-11-19-env/m6_rush.txt
"""
import json
import re
import statistics as st
from _lib import MAPS, run_many

R = "bots/_probe/rush.py"
jobs = []
for k in (4, 6):
    for m in MAPS:
        for s in (1, 2, 3, 4):
            jobs.append(dict(a=R, b="starter", mp=m, seed=s, tle=10, env={"RUSH_K": str(k)}, tag=f"K={k} rush=A"))
            jobs.append(dict(a="starter", b=R, mp=m, seed=s, tle=10, env={"RUSH_K": str(k)}, tag=f"K={k} rush=B"))
print("# M6 rush probe vs starter. --tle 10, 4 processes at once")
recs = run_many(jobs, procs=4, echo=False)
out = {}
for r in recs:
    print(f"$ RUSH_K={r['tag'][2]} " + r["cmd"] + f"   # {r['tag']}")
    print(json.dumps(r["result"]) + f"   # wall {r['wall_s']} s")
    if r["exit"] != 0 or r.get("tracebacks"):
        print(f"EXIT {r['exit']} tracebacks={r.get('tracebacks', 0)}")
for k in (4, 6):
    for m in MAPS:
        rs = [r for r in recs if r["tag"].startswith(f"K={k} ") and r["map"] == m]
        wins = kills = 0
        turns = []
        cpu = []
        for r in rs:
            side = r["tag"][-1]
            res = r["result"]
            if res["winner"] == side:
                wins += 1
                if res["win_condition"] == "core_destroyed":
                    kills += 1
                    turns.append(res["turns"])
            for ln in r.get("lab", []):
                mm = re.search(r"max_cpu_us=(\d+)", ln)
                if mm:
                    cpu.append(int(mm.group(1)))
        print(f"SUMMARY K={k} map={m} games={len(rs)} rush_wins={wins} by_core_destroyed={kills} "
              f"kill_turn median={st.median(turns) if turns else None} min={min(turns) if turns else None} max={max(turns) if turns else None} "
              f"rush_bot_max_cpu_us={max(cpu) if cpu else None}")
        out[f"K={k}:{m}"] = {"games": len(rs), "rush_wins": wins, "core_destroyed": kills, "kill_turns": turns,
                             "max_cpu_us": max(cpu) if cpu else None}
print(f"SUMMARY failed_commands={sum(1 for r in recs if r['exit'] != 0)} games_with_tracebacks={sum(1 for r in recs if r.get('tracebacks'))}")
json.dump(out, open(__file__.replace(".py", ".json"), "w"), indent=1, sort_keys=True)
