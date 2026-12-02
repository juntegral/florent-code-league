#!/usr/bin/env python3
"""v134 arms: copy BASE (an upload-shaped folder built from bots/v15 with the v134 pocket.py, e.g. SCRATCH/b4/v75) to
OUTDIR/<ARM> and append the arm's MAPCFG lines to its mapcfg.py.  python3 -I mk134.py BASE OUTDIR ARM [ARM...]"""
import os
import shutil
import sys

ARMS = {
    # W1: tjorn seat A "walk" - the first core turn of rounds 6..30 on which my core sees an enemy building on (7,10),
    #   one builder on (5,12): spike (6,11) from (5,11) or (6,12), then spike (6,9) from (5,9), then normal play. This is
    #   the head's MAPCFG line; the tested W1 is the head folder itself (mkup.py --src bots/v15), not this copy.
    "W1": ['MAPCFG["tjorn@3,13"] = dict(MAPCFG.get("tjorn@3,13", {}), **{"pocket.spike": '
           '(6, (5, 12), None, (7, 10), (8, 10), {"walk": ((6, 11), (6, 9)), "by": 30})})'],
    # W2: as W1, (6,9) first (off the (7,10) sentinel's south-west line), spawned on (4,12).
    "W2": ['MAPCFG["tjorn@3,13"] = dict(MAPCFG.get("tjorn@3,13", {}), **{"pocket.spike": '
           '(6, (4, 12), None, (7, 10), (8, 10), {"walk": ((6, 9), (6, 11)), "by": 30})})'],
    # W9: (6,9) alone (seat B's own spike tile mirrored), spawned on (4,12).
    "W9": ['MAPCFG["tjorn@3,13"] = dict(MAPCFG.get("tjorn@3,13", {}), **{"pocket.spike": '
           '(6, (4, 12), None, (7, 10), (8, 10), {"walk": ((6, 9),), "by": 30})})'],
}

base, out = sys.argv[1], sys.argv[2]
for arm in sys.argv[3:]:
    dst = os.path.join(out, arm)
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(base, dst, ignore=shutil.ignore_patterns("__pycache__"))
    with open(os.path.join(dst, "mapcfg.py"), "a") as f:
        f.write("\n# v134 arm %s (experiments/2026-12-02-v134-tjorn-a-pocket-spike/mk134.py)\n" % arm + "\n".join(ARMS[arm]) + "\n")
    print(arm, dst)
