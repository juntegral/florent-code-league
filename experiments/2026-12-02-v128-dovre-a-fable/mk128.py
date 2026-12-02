#!/usr/bin/env python3
"""v128 arms: copy BASE (an upload-shaped folder, e.g. SCRATCH/up/v75) to OUTDIR/<ARM> and append the arm's MAPCFG lines
to its mapcfg.py (several arms joined with "+").  python3 -I mk128.py BASE OUTDIR ARM [ARM...]"""
import hashlib
import os
import shutil
import sys

ARMS = {
    # NOC: the base without v124's dovre A choke.mines (13,5) - the server bot before v95 (fidelity check only).
    "NOC": ['MAPCFG["dovre@2,2"] = {k: v for k, v in MAPCFG.get("dovre@2,2", {}).items() if k != "choke.mines"}'],
    # I: option (a) - late land.intercept on seat A, a foe standing still within r2 50, from r150.
    "I": ['MAPCFG["dovre@2,2"] = dict(MAPCFG.get("dovre@2,2", {}), **{"land.intercept": '
          '(50, 10, 3, 6, (2, 2), None, 150, 0, 1)})'],
    # G: option (b)+(d)+(a) - home.guard (the core spawns a guard when an enemy builder lingers within Chebyshev 4 of my
    #    core block 3 turns from r150 and no builder of mine is within 5) + land.intercept from r150 (lingering foes).
    "G": ['MAPCFG["dovre@2,2"] = dict(MAPCFG.get("dovre@2,2", {}), **{"home.guard": (150, 4, 3, 10, 2, 30, (2, 2)), '
          '"land.intercept": (50, 10, 3, 6, (2, 2), None, 150, 0)})'],
    # Gs: as G with land.intercept `still` (a foe seen on the very same tile last turn).
    "Gs": ['MAPCFG["dovre@2,2"] = dict(MAPCFG.get("dovre@2,2", {}), **{"home.guard": (150, 4, 3, 10, 2, 30, (2, 2)), '
           '"land.intercept": (50, 10, 3, 6, (2, 2), None, 150, 0, 1)})'],
    # G2 / G2s: as G / Gs with the land.intercept tenth element hold 30 (a builder that saw the intruder itself stays
    #    within Chebyshev 2 of my core block up to 30 rounds after it last saw it, below its spike cap). From the G3 round
    #    on, icpt.py holds only builders born at or after r_from (the opening builders keep their work); G2 / G2s were
    #    run before that restriction (res_screen.jsonl).
    "G2": ['MAPCFG["dovre@2,2"] = dict(MAPCFG.get("dovre@2,2", {}), **{"home.guard": (150, 4, 3, 10, 2, 30, (2, 2)), '
           '"land.intercept": (50, 10, 3, 6, (2, 2), None, 150, 0, 0, 30)})'],
    "G2s": ['MAPCFG["dovre@2,2"] = dict(MAPCFG.get("dovre@2,2", {}), **{"home.guard": (150, 4, 3, 10, 2, 30, (2, 2)), '
            '"land.intercept": (50, 10, 3, 6, (2, 2), None, 150, 0, 1, 30)})'],
}
# OFF: the merged final folder with the v128 cell taken back out (home.guard / land.intercept off on dovre A) - the
#    paired base of the final-folder check.
ARMS["OFF"] = ['MAPCFG["dovre@2,2"] = {k: v for k, v in MAPCFG.get("dovre@2,2", {}).items() '
               'if k not in ("home.guard", "land.intercept")}']
ARMS["G3"] = ARMS["G2"]       # same lines, built after the born-from-r_from hold restriction
ARMS["G3s"] = ARMS["G2s"]


def h(d):
    m = hashlib.sha256()
    for n in sorted(os.listdir(d)):
        if n.endswith(".py"):
            m.update(open(os.path.join(d, n), "rb").read())
    return m.hexdigest()[:16]


base, out = sys.argv[1], sys.argv[2]
for arm in sys.argv[3:]:
    lines = []
    for part in arm.split("+"):
        lines += ARMS[part]
    dst = os.path.join(out, arm)
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(base, dst)
    with open(os.path.join(dst, "mapcfg.py"), "a") as f:
        f.write("\n# v128 arm %s (experiments/2026-12-02-v128-dovre-a-fable/mk128.py)\n" % arm + "\n".join(lines) + "\n")
    print(arm, dst, h(dst))
