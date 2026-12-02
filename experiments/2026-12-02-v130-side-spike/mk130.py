#!/usr/bin/env python3
"""v130 arms: copy BASE (an upload-shaped folder of this branch's bots/v15 with the switch off, e.g. SCRATCH/up/new_off)
to OUTDIR/<ARM> and append the arm's MAPCFG lines to its mapcfg.py.  python3 -I mk130.py BASE OUTDIR ARM [ARM...]"""
import hashlib
import os
import shutil
import sys

MAPS = ("aland", "andoya", "dovre", "fano", "gotland", "hallands", "heimaey", "inari", "lofoten", "oresund", "samso",
        "senja", "sognefjord", "tjorn", "varanger")
ON = "(100, 10, 20, 40)"
CELLS = ("fano@3,3", "fano@11,11", "sognefjord@2,11", "hallands@28,28", "samso@21,19")
ARMS = {
    # C: the candidate cells only, seat keys laid on the existing per-seat sets (sidespike.py with the v117 line-safe
    # tile filter)
    "C": ['MAPCFG[%r] = dict(MAPCFG.get(%r, {}), **{"side.spike": %s})' % (k, k, ON) for k in CELLS],
    # SS2: side.spike on every map, both seats (the general switch, for finding the cells; "SS" was the same with the
    # first sidespike.py, before one builder a target: res_s1.jsonl)
    "SS2": ['for _m in %r:\n    MAPCFG[_m] = dict(MAPCFG.get(_m, {}), **{"side.spike": %s})' % (MAPS, ON)],
}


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
        f.write("\n# v130 arm %s (experiments/2026-12-02-v130-side-spike/mk130.py)\n" % arm + "\n".join(lines) + "\n")
    print(arm, dst, h(dst))
