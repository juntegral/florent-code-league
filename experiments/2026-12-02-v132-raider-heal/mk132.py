#!/usr/bin/env python3
"""v132 arms: copy BASE (an upload-shaped folder of this branch's bots/v15 with the option off, e.g. SCRATCH/up/new_off)
to OUTDIR/<ARM> and append the arm's MAPCFG lines to its mapcfg.py.  python3 -I mk132.py BASE OUTDIR ARM [ARM...]"""
import hashlib
import os
import shutil
import sys

HEAL = ['def _heal132(tr, h):',
        '    return tr[:3] + tuple(tuple(e[:4]) + (dict(e[4] if len(e) > 4 else {}, heal=h),) for e in tr[3:])']


def arm(h):
    return HEAL + [
        'MAPCFG["sognefjord"] = dict(MAPCFG["sognefjord"], **{"throw.raid": _heal132(MAPCFG["sognefjord"]["throw.raid"], %s)})' % h,
        'MAPCFG["hallands"] = dict(MAPCFG["hallands"], **{"throw.raid": _heal132(MAPCFG["hallands"]["throw.raid"], %s)})' % h]


ARMS = {
    # H2: heal (near 4, hp_leave 16, keep 10, side 2, ban 30) on every live raider seat (sognefjord A/B, hallands B)
    "H2": arm("(4, 16, 10, 2, 30)"),
    # H1: the same with side 1 (a side-spike tile counts only when an enemy builder can build it without a step)
    "H1": arm("(4, 16, 10, 1, 30)"),
    # C1: H1 with the tending cap 24 (a counter-spike our healed spike out-damages dies in 4 hits, <= 16 rounds, + 8)
    "C1": arm("(4, 16, 10, 1, 30, 24)"),
}


def h(d):
    m = hashlib.sha256()
    for n in sorted(os.listdir(d)):
        if n.endswith(".py"):
            m.update(open(os.path.join(d, n), "rb").read())
    return m.hexdigest()[:16]


base, out = sys.argv[1], sys.argv[2]
for a in sys.argv[3:]:
    dst = os.path.join(out, a)
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(base, dst)
    with open(os.path.join(dst, "mapcfg.py"), "a") as f:
        f.write("\n# v132 arm %s (experiments/2026-12-02-v132-raider-heal/mk132.py)\n" % a + "\n".join(ARMS[a]) + "\n")
    print(a, dst, h(dst))
