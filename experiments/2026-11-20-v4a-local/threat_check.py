#!/usr/bin/env python3
"""Smoke check of the two new threat bots (bots/_probe/spike_mine_repair.py, spike_mine_block.py) against v3, and that
the hook added to bots/_probe/spike_mine.py left the plain bot unchanged (same result as in
experiments/2026-11-19-v3-local/gate_c.jsonl). Prints per game: result, spikes/mines/barriers built by the threat bot,
its heals, what v3 lost.
  python3 -I experiments/2026-11-20-v4a-local/threat_check.py"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402

GAMES = [("bots/_probe/spike_mine.py", "heimaey"), ("bots/_probe/spike_mine.py", "samso"),
         ("bots/_probe/spike_mine_repair.py", "heimaey"), ("bots/_probe/spike_mine_repair.py", "samso"),
         ("bots/_probe/spike_mine_block.py", "heimaey"), ("bots/_probe/spike_mine_block.py", "samso")]
old = {}
for l in open(os.path.join(ROOT, "experiments", "2026-11-19-v3-local", "gate_c.jsonl")):
    d = json.loads(l)
    if d["a"] == "bots/_probe/spike_mine.py" and d["seed"] == 1:
        old[d["map"]] = d["res"]
with tempfile.TemporaryDirectory() as tmp:
    for bot, mp in GAMES:
        rp = os.path.join(tmp, "r.replay26")
        cmd = [os.path.join(ROOT, ".venv", "bin", "fcode"), "run", bot, "bots/v3/c_report.py", "maps/%s.map26" % mp,
               "--seed", "1", "--tle", "10", "--json", "--mark", "0", "--replay", rp]
        p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        print("$ " + " ".join(cmd[1:-2]) + " --replay <tmp>")
        if p.returncode != 0:
            print("EXIT %d" % p.returncode)
            continue
        res = json.loads(p.stdout.strip().splitlines()[-1])
        out = decode.decode(rp)
        heals = sum(1 for e in out["events"] if e[1] == "heal" and e[3] == "A")
        built = {k: out["result"]["built"]["A"].get(k, 0) for k in ("spike", "mine", "barrier")}
        res.pop("replay", None)
        line = "  winner %s %s round %d; threat built %s, heals %d; v3 lost %s" % (
            res["winner"], res["win_condition"], res["turns"], built, heals, out["result"]["lost"]["B"])
        if bot.endswith("spike_mine.py") and mp in old:
            o = dict(old[mp])
            o.pop("replay", None)
            line += "; same result as v3-local gate_c: %s" % (o == res)
        print(line)
