"""M13: properties of the bot runtime the design depends on.
(a) bots/_probe/sandbox.py on dev_open12, --seed 1 twice and --seed 2 once (see its docstring).
(c) a candidate as one entry file: a folder with botlib.py, main.py (default settings) and
    c_alt.py (other settings); `fcode run <folder> <folder>/c_alt.py` - does each side get its own settings?
(b) the upload/run validator: three one-line bots using `except BaseException`, a bare `except`
    and `finally` (written to the scratch folder) - does the engine accept them?
Run: python3 experiments/2026-11-19-env/m13_sandbox.py > experiments/2026-11-19-env/m13_sandbox.txt
"""
import json
import os
import re
import subprocess
from _lib import FCODE, ROOT, SCRATCH, run_one

S = "bots/_probe/sandbox.py"
ids = {}
for seed, rep in ((1, 0), (1, 1), (2, 0)):
    r = run_one(S, S, "dev_open12", seed, tle=10)
    print("$ " + r["cmd"] + f"   # rep {rep}")
    for ln in r.get("lab", []):
        if rep == 0 or "spawned bot" in ln:
            print("LAB " + ln)
    print(json.dumps(r["result"]) + f"   # wall {r['wall_s']} s; tracebacks on stderr: {r.get('tracebacks', 0)}")
    ids[(seed, rep)] = [int(m.group(1)) for ln in r.get("lab", []) for m in [re.search(r"spawned bot id=(\d+)", ln)] if m]
print(f"SUMMARY bot ids seed 1 run 1 == seed 1 run 2: {ids[(1, 0)] == ids[(1, 1)]}; seed 1 == seed 2: {ids[(1, 0)] == ids[(2, 0)]}")

# each test bot sits in its own folder: the engine validates every .py file of the bot's folder
import shutil
shutil.rmtree(os.path.join(SCRATCH, "val"), ignore_errors=True)
SRC = {
    "except_BaseException": "try:\n            pass\n        except BaseException:\n            pass",
    "bare_except": "try:\n            pass\n        except:\n            pass",
    "finally_block": "try:\n            pass\n        finally:\n            pass",
    "except_Exception": "try:\n            pass\n        except Exception:\n            pass",
}
for name, body in SRC.items():
    d = os.path.join(SCRATCH, "val", name)
    os.makedirs(d)
    path = os.path.join(d, "main.py")
    with open(path, "w") as f:
        f.write("class Player:\n    def run(self, ct):\n        " + body + "\n        if ct.get_current_round() >= 1:\n            ct.resign('x')\n")
    p = subprocess.run([FCODE, "run", d, d, "maps/dev/dev_open12.map26", "--seed", "1", "--tle", "10", "--mark", "0", "--json",
                        "--replay", os.path.join(d, "r.replay26")], cwd=ROOT, capture_output=True, text=True)
    both = (p.stdout + p.stderr).strip()
    out = both.splitlines()[-1] if both else ""
    out = re.sub(r'"replay": "[^"]*", ', "", out)
    print(f"VALIDATOR {name}: exit={p.returncode} {out[:300]}")
# a second .py file in the same folder is validated too, even when it is not imported
d = os.path.join(SCRATCH, "val", "except_Exception")
with open(os.path.join(d, "unused_sibling.py"), "w") as f:
    f.write("def f():\n    try:\n        pass\n    finally:\n        pass\n")
p = subprocess.run([FCODE, "run", d, d, "maps/dev/dev_open12.map26", "--seed", "1", "--tle", "10", "--mark", "0", "--json",
                    "--replay", os.path.join(d, "r.replay26")], cwd=ROOT, capture_output=True, text=True)
both = (p.stdout + p.stderr).strip()
out = both.splitlines()[-1] if both else ""
print(f"VALIDATOR valid main.py + an unimported sibling file with `finally`: exit={p.returncode} {out[:300]}")

# (c) candidate = one entry file next to the shared modules
d = os.path.join(SCRATCH, "val", "cand")
os.makedirs(d)
open(os.path.join(d, "botlib.py"), "w").write(
    "import sys\n\n\ndef make_player(cfg):\n    class Player:\n        def run(self, ct):\n"
    "            if ct.get_current_round() == 0:\n                print('LAB settings seen by team', ct.get_team().name, cfg, file=sys.stderr)\n"
    "            if ct.get_current_round() >= 1:\n                ct.resign('x')\n    return Player\n")
open(os.path.join(d, "main.py"), "w").write("from botlib import make_player\nPlayer = make_player({'name': 'default', 'n': 5})\n")
open(os.path.join(d, "c_alt.py"), "w").write("from botlib import make_player\nPlayer = make_player({'name': 'alt', 'n': 7})\n")
p = subprocess.run([FCODE, "run", d, os.path.join(d, "c_alt.py"), "maps/dev/dev_open12.map26", "--seed", "1", "--tle", "10", "--mark", "0",
                    "--json", "--replay", os.path.join(d, "r.replay26")], cwd=ROOT, capture_output=True, text=True)
print("$ .venv/bin/fcode run <scratch>/cand <scratch>/cand/c_alt.py maps/dev/dev_open12.map26 --seed 1 --tle 10 --mark 0 --json --replay <scratch>/r.replay26")
for ln in p.stderr.splitlines():
    if ln.startswith("LAB "):
        print("CANDIDATE " + ln)
print(f"CANDIDATE exit={p.returncode}")
