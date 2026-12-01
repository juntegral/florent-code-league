#!/usr/bin/env python3
"""Job files for experiments/2026-11-30-v74-enddump/rungames.py (UP = scratch root holding new/ = mkup of this build,
cur/ = mkup of the active bot (v65, rusht, cutt), g/pup/<cell> = the gauntlet's TF puppets).
  python3 -I experiments/2026-11-30-v74-enddump/mkjobs.py OUT_TB.txt OUT_OTHER.txt"""
import sys

tb, other = sys.argv[1:3]
with open(tb, "w") as f:
    for s in (1, 2, 3):
        f.write("varanger %d new/v74log g/pup/tf_varanger_A\n" % s)
        f.write("varanger %d g/pup/tf_varanger_B new/v74log\n" % s)
        f.write("oresund %d new/v74log g/pup/tf_oresund_A\n" % s)
        f.write("oresund %d g/pup/tf_oresund_B new/v74log\n" % s)
    for m in ("inari", "oresund", "varanger"):
        f.write("%s 1 new/v74log new/v74\n" % m)
MAPS = ("aland", "andoya", "dovre", "fano", "gotland", "hallands", "heimaey", "lofoten", "samso", "senja", "sognefjord",
        "tjorn")
with open(other, "w") as f:
    for m in MAPS:
        for me, base in (("new/v74log", "new/v74"), ("cur/v65log", "cur/v65")):
            f.write("%s 1 %s %s\n" % (m, me, base))
            for opp in ("cur/rusht", "cur/cutt"):
                f.write("%s 1 %s %s\n" % (m, me, opp))
                f.write("%s 1 %s %s\n" % (m, opp, me))
