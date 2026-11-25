"""Upload-shaped folders of a bots/v15 tree for this build's 69-game reruns and upload_lint (scratch, outside the repo):
every bots/v15/*.py except the files the argument-8 upload folders left out (diag_placebo.py, main_ship3d_mark.py,
ref_A.py, ref_C.py; as experiments/2026-11-25-build-c1n-e3/mkfolders.py), and a main.py:
  r3a   SHIP3D + RELAY (line.relay True) + MARK                  (the 69-game rerun arm; upload_lint of the R3 entry)
  off   SHIP3D + MARK                                          (line.relay False: the uploaded v15 base shape)
  r3arep  SHIP3D + RELAY + MARK + REPORT  (diagnosis only: debug.report prints the exception guard's V3ERR lines, which
          the upload shape keeps silent; used to count caught exceptions over the 69 games)
cpu.soft_us is left at its params value (5000), as in the uploaded folders, so a rerun can equal the server game.
  python3 -I experiments/2026-11-25-build-r3active/mkfolders.py TREE/bots/v15 OUTDIR"""
import os, shutil, sys
SKIP = {"diag_placebo.py", "main_ship3d_mark.py", "ref_A.py", "ref_C.py"}
MAIN = '''"""%s (experiments/2026-11-25-build-r3active)."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(%s))


class Player(_Base):
    pass
'''
SETS = {"r3a": "SHIP3D, RELAY, MARK", "off": "SHIP3D, MARK", "r3arep": "SHIP3D, RELAY, MARK, REPORT"}
src, out = sys.argv[1], sys.argv[2]
if os.path.abspath(out).startswith(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")) + "/"):
    raise SystemExit("OUTDIR must be outside the repo")
for name, sets in SETS.items():
    d = os.path.join(out, name)
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    for f in sorted(os.listdir(src)):
        if f.endswith(".py") and f not in SKIP:
            shutil.copy(os.path.join(src, f), os.path.join(d, f))
    open(os.path.join(d, "main.py"), "w").write(MAIN % (name, sets))
    print("wrote", d)
