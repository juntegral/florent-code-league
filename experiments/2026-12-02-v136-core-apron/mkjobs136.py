#!/usr/bin/env python3
"""v136 job files (lines `US OPP MAP SEAT SEED`, run136.py), most needed first (shared box: 2 games at once).
  python3 -I mkjobs136.py OUTDIR
jobs_screen.txt: head (bots/v15 HEAD, switches off) / AP (apron from r150 + trap + finish, every map) / AE (the same from
  r20) on the cells we lose by core kill (puppets: seed 1 only - a puppet game is the same game on every seed, v128 2) and
  the archetypes (RUSHT, CUTT, SPIKER, SENTRY, mirror) on dovre A and tjorn B seeds 1-2.
jobs_main.txt (after the screen picks an arm per cell): seeds 1-6 / jobs_fresh.txt seeds 7-12, written by hand."""
import os
import sys

out = sys.argv[1]
PUPS = [
    # dovre A (v128 home.guard cell; TF won there - keep it)
    ("pup:fab92am_dovre_A", "dovre", "A"), ("pup:fab88am_dovre_A", "dovre", "A"), ("pup:fab88a_dovre_A", "dovre", "A"),
    ("pup:tf88a_dovre_A", "dovre", "A"), ("pup:clk78_dovre_A", "dovre", "A"), ("pup:clk78b_dovre_A", "dovre", "A"),
    # tjorn B
    ("pup:o193b_tjorn_B", "tjorn", "B"), ("pup:o1_90b_tjorn_B", "tjorn", "B"), ("pup:fab92b_tjorn_B", "tjorn", "B"),
    ("pup:tf92b_tjorn_B", "tjorn", "B"), ("pup:clk93b_tjorn_B", "tjorn", "B"),
    # hallands B
    ("pup:tf88_hallands_B", "hallands", "B"), ("pup:fab87_hallands_B", "hallands", "B"),
    ("pup:clk85_hallands_B", "hallands", "B"),
    # samso A
    ("pup:tf88_samso_A", "samso", "A"), ("pup:tf84_samso_A", "samso", "A"),
    # fano
    ("pup:tf92b_fano_B", "fano", "B"), ("pup:o192b_fano_B", "fano", "B"), ("pup:fabm90b_fano_B", "fano", "B"),
    ("pup:tf90a_fano_A", "fano", "A"), ("pup:o188a_fano_A", "fano", "A"), ("pup:fab92a_fano_A", "fano", "A"),
]
ARCH = ["rusht", "cutt", "spiker", "sentry", "mirror"]
with open(os.path.join(out, "jobs_screen.txt"), "w") as f:
    for us in ("head", "AP"):
        for o, m, s in PUPS:
            f.write("%s %s %s %s 1\n" % (us, o, m, s))
    for seed in (1, 2):
        for o in ARCH:
            for m, s in (("dovre", "A"), ("tjorn", "B")):
                for us in ("head", "AP"):
                    f.write("%s %s %s %s %d\n" % (us, o, m, s, seed))
    for o, m, s in PUPS:
        if m != "dovre":
            f.write("AE %s %s %s 1\n" % (o, m, s))
