#!/usr/bin/env python3
"""Does LOG change behaviour? Same branch game (5f82f950 game 2, server 12, opponent puppet react from 0, same seed, --tle 10), our side
run as bots/v13/main.py (SHIP3, no report), c_report_duel3.py (SHIP3 + REPORT) and c_log_ship3.py (SHIP3 + LOG); fidelity of each
local replay against the main.py one. python3 -I experiments/2026-11-22-switch-diag/log_equiv.py"""
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import branch  # noqa: E402

gid = "5f82f950-d482-42b2-9418-6652f05f7861_game_2"
s = [x for x in json.load(open(os.path.join(HERE, "selection.json"))) if x["match_id"] + "_game_%d" % x["n"] == gid][0]
SCR = os.environ.get("FLORENT_SCRATCH") or "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/florent"
work = os.path.join(os.path.dirname(SCR), "switchdiag", gid)
opp = os.path.join(work, "opp", "main.py")
print("$ python3 -I experiments/2026-11-22-switch-diag/log_equiv.py   (%s, %s, seat %s)" % (gid, s["map"], s["our_side"]))


def run(entry):
    loc = os.path.join(work, "equiv_%s.replay26" % entry)
    ours = os.path.join(ROOT, "bots", "v13", entry + ".py")
    a, b = (ours, opp) if s["our_side"] == "A" else (opp, ours)
    cmd = [os.path.join(ROOT, ".venv", "bin", "fcode"), "run", a, b, "maps/%s.map26" % s["map"], "--seed", str(s["seed"]), "--tle", "10",
           "--json", "--mark", "0", "--replay", loc]
    p = subprocess.run(cmd, cwd=ROOT, env=dict(os.environ, PUPPET_REACT_FROM="0"), capture_output=True, text=True)
    if p.returncode:
        print("EXIT %d %s" % (p.returncode, " ".join(cmd[1:])))
    return loc


with ThreadPoolExecutor(2) as ex:
    locs = list(ex.map(run, ["main", "c_report_duel3"]))
locs.append(run("c_log_ship3"))
for name, l in zip(("c_report_duel3", "c_log_ship3"), locs[1:]):
    f = branch.fidelity(locs[0], l)
    print("main.py vs %s: first divergence %s, result %s | %s" % (name, f["first_divergence"], f["result_server"], f["result_local"]))
