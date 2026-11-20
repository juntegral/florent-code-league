#!/usr/bin/env python3
"""CPU with one game at a time: the six v9 games with the largest turn times in a_health, b_main, c_graph and c_local
(run 4 in parallel), each rerun alone with that v9 arm and with v4d in its seat. Prints the command, then max exec time per unit turn,
turns >= 5 ms and timed-out turns from the replay (tools/replay/decode.py).
  python3 -I experiments/2026-11-20-v9-local/cpu_solo.py > experiments/2026-11-20-v9-local/cpu_solo.txt"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402

rows = []
for n in ("a_health", "b_main", "c_graph", "c_local"):
    for l in open(os.path.join(HERE, n + ".jsonl")):
        d = json.loads(l)
        for t, me in (("A", d["a"]), ("B", d["b"])):
            if me.startswith("bots/v9/"):
                rows.append((d["replay"]["max_exec_us"][t], d["a"].replace("bots/v9/main.py", "bots/v9/c_report.py"),
                             d["b"].replace("bots/v9/main.py", "bots/v9/c_report.py"), d["map"], d["seed"]))
rows.sort(reverse=True)
pick = []
for x in rows:
    if len(pick) >= 6:
        break
    if x[1:] not in pick:
        pick.append(x[1:])
with tempfile.TemporaryDirectory() as tmp:
    for a, b, mp, seed in pick:
        for who in ("v9", "v4d"):
            sw = (lambda s: s.replace("bots/v9/c_report_local.py", "bots/v4d/c_report.py").replace("bots/v9/c_report.py", "bots/v4d/c_report.py")) if who == "v4d" else (lambda s: s)
            rp = os.path.join(tmp, "r.replay26")
            cmd = [os.path.join(ROOT, ".venv", "bin", "fcode"), "run", sw(a), sw(b), "maps/%s.map26" % mp, "--seed", str(seed),
                   "--tle", "10", "--json", "--mark", "0", "--replay", rp]
            p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
            print("$ .venv/bin/fcode " + " ".join(cmd[2:-1]) + " <tmp>  (run alone)")
            if p.returncode != 0:
                print("EXIT %d" % p.returncode)
                continue
            res = decode.decode(rp)["result"]
            print("  max_exec_us %s turns >= 5 ms %s tle %s" % (res["max_exec_us"], res["slow_turns_5ms"], res["tle_turns"]))
            sys.stdout.flush()
