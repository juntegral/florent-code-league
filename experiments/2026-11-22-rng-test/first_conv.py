#!/usr/bin/env python3
"""First conveyor build of our team (round, tile, dir) per entry / map / seed against the sentinel probe, from the replays of run_rng.py."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "replay"))
import branch
from run_rng import keyed, WORK
for e in ("base", "cpu", "seed", "noyield"):
    for m in ("senja", "fano", "dovre", "hallands"):
        row = []
        for s in (1, 2, 3):
            kd, _ = keyed(branch.build_script("%s/%s_sentinel_%s_%s.replay26" % (WORK, e, m, s), check_holdout=False))
            f = next(((r, act) for r in sorted(kd) for (k, act), n in kd[r].items() if act[0] == "build" and act[1] == "conveyor"), None)
            row.append("r%d %s" % (f[0], " ".join(map(str, f[1][2:]))) if f else "-")
        print("%-8s %-9s seed1: %-14s seed2: %-14s seed3: %-14s" % (e, m, *row))
