#!/usr/bin/env python3
"""v137 job files (lines `US OPP MAP SEAT SEED`, run137.py).  python3 -I mkjobs137.py OUTDIR
jobs_arm137.txt   the arm S3 (bots.siege 3 on dovre) on dovre A and B: RUSHT CUTT mirror SPIKER SENTRY seeds 1-6, the
                  dovre puppets seeds 1-3 (A: Fable fab92am (v128's faithful puppet) and fab88a, TF tf88a, Clankers
                  clk78b; B: TF tf78, Clankers clk79, Fable fab61). The base runs only where the arm's switch fired
                  (jobs_base137.txt, made from the results by pairs137.py) plus a sample of non-fired games (same game
                  expected, checked).
jobs_ident137.txt the head's code with the switch off (N137) against the base (origin head), seed 1: same game expected.
jobs_other137.txt the other worst cells (switch off there, identity expected): v75 and S3 seed 1 vs RUSHT and CUTT on
                  hallands B, fano A, fano B, tjorn A, tjorn B, samso A, samso B."""
import os
import sys

out = sys.argv[1]
ARCH = ["rusht", "cutt", "mirror", "spiker", "sentry"]
PUP = {"A": ["pup:fab92am_dovre_A", "pup:fab88a_dovre_A", "pup:tf88a_dovre_A", "pup:clk78b_dovre_A"],
       "B": ["pup:tf78_dovre_B", "pup:clk79_dovre_B", "pup:fab61_dovre_B"]}
with open(os.path.join(out, "jobs_arm137.txt"), "w") as f:
    for seed in range(1, 7):
        for seat in ("A", "B"):
            for o in ARCH:
                f.write("S3 %s dovre %s %d\n" % (o, seat, seed))
            if seed <= 3:
                for o in PUP[seat]:
                    f.write("S3 %s dovre %s %d\n" % (o, seat, seed))
with open(os.path.join(out, "jobs_ident137.txt"), "w") as f:
    for o, m, seat in (("rusht", "dovre", "A"), ("cutt", "dovre", "B"), ("pup:fab92am_dovre_A", "dovre", "A"),
                       ("cutt", "fano", "B"), ("rusht", "tjorn", "A"), ("spiker", "hallands", "B")):
        for us in ("v75", "N137"):
            f.write("%s %s %s %s 1\n" % (us, o, m, seat))
with open(os.path.join(out, "jobs_other137.txt"), "w") as f:
    for m, seat in (("hallands", "B"), ("fano", "A"), ("fano", "B"), ("tjorn", "A"), ("tjorn", "B"), ("samso", "A"),
                    ("samso", "B")):
        for o in ("rusht", "cutt"):
            for us in ("v75", "S3"):
                f.write("%s %s %s %s 1\n" % (us, o, m, seat))
