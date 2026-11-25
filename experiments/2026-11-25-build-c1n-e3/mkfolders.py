"""Upload-shaped folders of a bots/v15 tree for the local reruns and upload_lint of this build (scratch, outside the
repo): every bots/v15/*.py except the files the argument-8 upload folders left out (diag_placebo.py,
main_ship3d_mark.py, ref_A.py, ref_C.py; as experiments/2026-11-25-build-c1b1/mkfolders.py), and a main.py:
  hold_log   SHIP3D + HOLD  (line.hold True, the C1 build of c1b1) + MARK + debug.log   (rerun arm, comparison)
  holdn_log  SHIP3D + HOLDN (line.hold "chain", C1n)                + MARK + debug.log   (rerun arm)
  holdn      SHIP3D + HOLDN + MARK          (the upload shape of the C1n entry; upload_lint)
  fold       SHIP3D + FOLD  + MARK          (the upload shape of the fold entry; upload_lint)
  python3 -I experiments/2026-11-25-build-c1n-e3/mkfolders.py TREE/bots/v15 OUTDIR"""
import os, shutil, sys
SKIP = {"diag_placebo.py", "main_ship3d_mark.py", "ref_A.py", "ref_C.py"}
MAIN = '''"""%s (experiments/2026-11-25-build-c1n-e3)."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(%s))


class Player(_Base):
    pass
'''
SETS = {"hold_log": "SHIP3D, HOLD, MARK, {\"debug.log\": True}", "holdn_log": "SHIP3D, HOLDN, MARK, {\"debug.log\": True}",
        "holdn": "SHIP3D, HOLDN, MARK", "fold": "SHIP3D, FOLD, MARK"}
src, out = sys.argv[1], sys.argv[2]
for name, sets in SETS.items():
    d = os.path.join(out, name)
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    for f in sorted(os.listdir(src)):
        if f.endswith(".py") and f not in SKIP:
            shutil.copy(os.path.join(src, f), os.path.join(d, f))
    open(os.path.join(d, "main.py"), "w").write(MAIN % (name, sets))
    print("wrote", d)
