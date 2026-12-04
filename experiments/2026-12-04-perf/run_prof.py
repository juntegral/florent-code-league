"""Run the profiled games: 4 big maps x 2 seats vs OPP, our wrapped bot (perfwrap.py) writing per-turn CPU.
  python3 -I experiments/2026-12-04-perf/run_prof.py WRAPPED_BOT OPP OUT_DIR [PROF_US] [-P n] [--maps a,b] [--seed s]
OUT_DIR/<map>_<seat>/ gets t_*.tsv (and p_*.prof with PROF_US), plus the game's stdout (DL marks) as dl.txt."""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

FC = "/home/user/florent-code-league/.venv/bin/fcode"
a = sys.argv[1:]
us, opp, out = os.path.abspath(a[0]), os.path.abspath(a[1]), os.path.abspath(a[2])
prof = a[3] if len(a) > 3 and not a[3].startswith("-") else "0"
P = int(a[a.index("-P") + 1]) if "-P" in a else 4
maps = a[a.index("--maps") + 1].split(",") if "--maps" in a else ["hallands", "lofoten", "dovre", "aland"]
seed = a[a.index("--seed") + 1] if "--seed" in a else "1"
root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def one(j):
    m, seat = j
    d = os.path.join(out, "%s_%s" % (m, seat))
    os.makedirs(d, exist_ok=True)
    env = dict(os.environ, PERF_OUT=d, PERF_PROF=prof)
    x, y = (us, opp) if seat == "A" else (opp, us)
    with open(os.path.join(d, "dl.txt"), "w") as fo, open(os.path.join(d, "err.txt"), "w") as fe:
        subprocess.run([FC, "run", x, y, os.path.join(root, "maps", m + ".map26"), "--seed", seed, "--json",
                        "--replay", os.path.join(d, "g.r26")], stdout=fo, stderr=fe, env=env, cwd=root)
    return d


with ThreadPoolExecutor(P) as ex:
    for d in ex.map(one, [(m, s) for m in maps for s in "AB"]):
        print(d, flush=True)
