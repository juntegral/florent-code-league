#!/usr/bin/env python3
"""v135 arms: copy BASE (an upload-shaped folder of this branch's bots/v15 with the switches off, SCRATCH/up/base) to
OUTDIR/<ARM> and append the arm's MAPCFG lines to its mapcfg.py.  python3 -I mk135.py BASE OUTDIR ARM [ARM...]
An arm name may join parts with "+". A part "X@cells" is not used: the cell sets are named below."""
import hashlib
import os
import shutil
import sys

MAPS = ("aland", "andoya", "dovre", "fano", "gotland", "hallands", "heimaey", "inari", "lofoten", "oresund", "samso",
        "senja", "sognefjord", "tjorn", "varanger")


def every(d):
    return ['for _m in %r:\n    MAPCFG[_m] = dict(MAPCFG.get(_m, {}), **%r)' % (MAPS, d),
            # seat keys (map@x,y) are laid over the map key: give them the arm too
            'for _k in [k for k in MAPCFG if "@" in k]:\n    MAPCFG[_k] = dict(MAPCFG[_k], **%r)' % (d,)]


ARMS = {
    # promote + free R* + seal + retake, every map and seat
    "RC": every({"reconnect.on": (99, 60, 1), "reconnect.seal": 8, "reconnect.retake": 20}),
    "RC2": every({"reconnect.on": (99, 60, 1), "reconnect.seal": 8, "reconnect.retake": 20}),  # = RC, rebuilt after the preempt fix
    "RC3": every({"reconnect.on": (99, 60, 1), "reconnect.seal": 8, "reconnect.retake": 20, "reconnect.preempt": True}),
    "RCX": every({"reconnect.preempt": True}),                           # preempt only
    "RCP": every({"reconnect.on": (99, 60, 1)}),                          # promote + free R* only
    "RCQ": every({"reconnect.on": (99, 60, 0)}),                          # promote, R* kept
    "RCS": every({"reconnect.seal": 8}),                                  # seal only
    "RCT": every({"reconnect.retake": 20}),                               # retake only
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
    for suf, main in (("", None), ("log", "c_log_v75.py")):
        dst = os.path.join(out, arm + suf)
        shutil.rmtree(dst, ignore_errors=True)
        shutil.copytree(base, dst)
        with open(os.path.join(dst, "mapcfg.py"), "a") as f:
            f.write("\n# v135 arm %s (experiments/2026-12-02-v135-relink/mk135.py)\n" % arm + "\n".join(lines) + "\n")
        if main:
            src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "bots", "v15", main)
            shutil.copy(src, os.path.join(dst, "main.py"))
        print(arm + suf, dst, h(dst))
