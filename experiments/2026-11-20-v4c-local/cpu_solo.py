#!/usr/bin/env python3
"""(d) CPU with one game at a time: the v4c games with the largest turn times in (b) (b_v4c.jsonl), plus the games
with the most spike activity (lofoten, fano), and the same games with v3 in v4c's place. Prints the command, then the max
exec time per unit turn, the turns >= 5 ms and the timed-out turns from the replay (tools/replay/decode.py).
  python3 -I experiments/2026-11-20-v4c-local/cpu_solo.py > experiments/2026-11-20-v4c-local/cpu_solo.txt"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402

V4 = "bots/v4c/c_report.py"
rows = []
for l in open(os.path.join(HERE, "b_v4c.jsonl")):
    d = json.loads(l)
    t = "A" if d["a"] == V4 else "B"
    rows.append((d["replay"]["max_exec_us"][t], d["a"], d["b"], d["map"], d["seed"]))
rows.sort(reverse=True)
pick = []
for x in rows:
    if len(pick) >= 6:
        break
    if x[1:] not in pick:
        pick.append(x[1:])
for mp in ("lofoten", "fano"):
    g = ("bots/_probe/spike_mine.py", V4, mp, 1)
    if g not in pick:
        pick.append(g)
with tempfile.TemporaryDirectory() as tmp:
    for a, b, mp, seed in pick:
        for who in ("v4c", "v3"):
            aa = a.replace("bots/v4c/", "bots/v3/") if who == "v3" else a
            bb = b.replace("bots/v4c/", "bots/v3/") if who == "v3" else b
            rp = os.path.join(tmp, "r.replay26")
            cmd = [os.path.join(ROOT, ".venv", "bin", "fcode"), "run", aa, bb, "maps/%s.map26" % mp, "--seed", str(seed),
                   "--tle", "10", "--json", "--mark", "0", "--replay", rp]
            p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
            print("$ .venv/bin/fcode " + " ".join(cmd[2:-1]) + " <tmp>  (run alone)")
            if p.returncode != 0:
                print("EXIT %d" % p.returncode)
                continue
            res = decode.decode(rp)["result"]
            print("  max_exec_us %s turns >= 5 ms %s tle %s" % (res["max_exec_us"], res["slow_turns_5ms"], res["tle_turns"]))
            sys.stdout.flush()
