#!/usr/bin/env python3
"""Stand-alone probe for R-HEAL-01 (register: stated, unprobed), added for bots/v3 which heals its core and sentinels.
  python3 -I -B rules/probes/check_heal.py
Runs `fcode run rules/probes/bots/v3_heal rules/probes/bots/v3_heal maps/dev/dev_open12.map26 --seed 1 --tle 10 --json
--mark 0 --replay <tmp>` and asserts: the heal was allowed, +4 HP (16 -> 20) and -1 Ti in the same turn. Prints PASS/FAIL,
exits 1 on FAIL. Nothing is written into the repo."""
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
bot = os.path.join(HERE, "bots", "v3_heal")
with tempfile.TemporaryDirectory() as tmp:
    p = subprocess.run([os.path.join(ROOT, ".venv", "bin", "fcode"), "run", bot, bot,
                        os.path.join(ROOT, "maps", "dev", "dev_open12.map26"), "--seed", "1", "--tle", "10", "--json",
                        "--mark", "0", "--replay", os.path.join(tmp, "r.replay26")], capture_output=True, text=True, cwd=ROOT)
lines = [ln for ln in p.stderr.splitlines() if ln.startswith("HP ")]
for ln in lines:
    print(ln)
m = [re.search(r"heal can=(\w+) hp_before=(\d+) hp_after=(\d+) ti_before=(\d+) ti_after=(\d+)", ln) for ln in lines]
m = [x for x in m if x]
nxt = [re.search(r"next round hp=(\d+)", ln) for ln in lines]
nxt = [x for x in nxt if x]
ok = bool(m) and m[0].group(1) == "True" and int(m[0].group(2)) == 16 and int(m[0].group(4)) - int(m[0].group(5)) == 1 \
    and ((int(m[0].group(3)) == 20) or (nxt and int(nxt[0].group(1)) == 20))
print(("PASS" if ok else "FAIL") + " heal [R-HEAL-01]")
sys.exit(0 if ok else 1)
