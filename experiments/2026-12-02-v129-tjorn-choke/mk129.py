#!/usr/bin/env python3
"""v129 arms: copy BASE (an upload-shaped folder built from bots/v15 with pocket.py, e.g. SCRATCH/b2/v75) to
SCRATCH/up/<ARM> and append the arm's MAPCFG lines to its mapcfg.py.  python3 -I mk129.py BASE OUTDIR ARM [ARM...]
(an ARM name may join parts with "+")."""
import hashlib
import os
import shutil
import sys

ARMS = {
    # PA: tjorn seat A pocket spike - spawn r4 on (5,14), launcher (5,13), thrown onto (7,10), spike (8,10).
    "PA": ['MAPCFG["tjorn@3,13"] = dict(MAPCFG.get("tjorn@3,13", {}), **{"pocket.spike": '
           '(4, (5, 14), (5, 13), (7, 10), (8, 10), {})})'],
    # PB: tjorn seat B (the mirror) - spawn r1 on (16,14), launcher (16,13), thrown onto (14,10), spike (13,10).
    "PB": ['MAPCFG["tjorn@17,13"] = dict(MAPCFG.get("tjorn@17,13", {}), **{"pocket.spike": '
           '(1, (16, 14), (16, 13), (14, 10), (13, 10), {})})'],
    # PB4: as PB, spawn r4 (the same round as seat A).
    "PB4": ['MAPCFG["tjorn@17,13"] = dict(MAPCFG.get("tjorn@17,13", {}), **{"pocket.spike": '
            '(4, (16, 14), (16, 13), (14, 10), (13, 10), {})})'],
    # GA / GB: gated - the launcher throws only when a race unit of mine has met an enemy unit (S_CTRL DROP) or it
    #   sees an enemy builder itself, at the latest r6; spawn r4 on both seats; the builder stays on T (heals).
    "GA": ['MAPCFG["tjorn@3,13"] = dict(MAPCFG.get("tjorn@3,13", {}), **{"pocket.spike": '
           '(4, (5, 14), (5, 13), (7, 10), (8, 10), {"gate": "drop", "by": 6})})'],
    "GB": ['MAPCFG["tjorn@17,13"] = dict(MAPCFG.get("tjorn@17,13", {}), **{"pocket.spike": '
           '(4, (16, 14), (16, 13), (14, 10), (13, 10), {"gate": "drop", "by": 6})})'],
    # QA / QB: as GA / GB, and the pocket builder self-destructs once no enemy builder was in sight for 5 rounds.
    "QA": ['MAPCFG["tjorn@3,13"] = dict(MAPCFG.get("tjorn@3,13", {}), **{"pocket.spike": '
           '(4, (5, 14), (5, 13), (7, 10), (8, 10), {"gate": "drop", "by": 6, "quiet": 5})})'],
    "QB": ['MAPCFG["tjorn@17,13"] = dict(MAPCFG.get("tjorn@17,13", {}), **{"pocket.spike": '
           '(4, (16, 14), (16, 13), (14, 10), (13, 10), {"gate": "drop", "by": 6, "quiet": 5})})'],
    # LA: "late" - the core spawns on (5,14) at r6 only when S_CTRL holds DROP and it sees no enemy builder; launcher
    #   (5,13) r7, thrown onto (7,10) r8 (even with an enemy on (8,10): the body blocks (7,10)), spike (8,10) when free.
    "LA": ['MAPCFG["tjorn@3,13"] = dict(MAPCFG.get("tjorn@3,13", {}), **{"pocket.spike": '
           '(6, (5, 14), (5, 13), (7, 10), (8, 10), {"late": True, "by": 8, "quiet": 5})})'],
    # SA / SB: ungated (always thrown at r6), quiet 5.
    "SA": ['MAPCFG["tjorn@3,13"] = dict(MAPCFG.get("tjorn@3,13", {}), **{"pocket.spike": '
           '(4, (5, 14), (5, 13), (7, 10), (8, 10), {"by": 6, "quiet": 5})})'],
    "SB": ['MAPCFG["tjorn@17,13"] = dict(MAPCFG.get("tjorn@17,13", {}), **{"pocket.spike": '
           '(4, (16, 14), (16, 13), (14, 10), (13, 10), {"by": 6, "quiet": 5})})'],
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
    shutil.copytree(base, dst, ignore=shutil.ignore_patterns("__pycache__"))
    with open(os.path.join(dst, "mapcfg.py"), "a") as f:
        f.write("\n# v129 arm %s (experiments/2026-12-02-v129-tjorn-choke/mk129.py)\n" % arm + "\n".join(lines) + "\n")
    print(arm, dst, h(dst))
