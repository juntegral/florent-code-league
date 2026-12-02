#!/usr/bin/env python3
"""v136 main / fresh jobs for the candidates FIN (spike.trap + apron.siege on six seats) and FINA (FIN + the apron on
dovre A). python3 -I mkjobs136b.py OUTDIR  ->  jobs_main.txt (puppets seed 1, archetypes seeds 1-2) and
jobs_fresh.txt (archetypes seeds 7-8, never looked at while choosing). head rows already in res_screen.jsonl are
skipped by run136.py only when the file is passed as OUT; they are listed again here and run once more (determinism
check)."""
import os
import sys

out = sys.argv[1]
SEATS = [("dovre", "A"), ("tjorn", "B"), ("hallands", "B"), ("samso", "A"), ("fano", "A"), ("fano", "B")]
PUPS = {
    ("dovre", "A"): ["fab92am_dovre_A", "fab88am_dovre_A", "fab88a_dovre_A", "tf88a_dovre_A", "clk78_dovre_A",
                     "clk78b_dovre_A"],
    ("tjorn", "B"): ["o193b_tjorn_B", "o1_90b_tjorn_B", "fab92b_tjorn_B", "tf92b_tjorn_B", "clk93b_tjorn_B"],
    ("hallands", "B"): ["tf88_hallands_B", "fab87_hallands_B", "clk85_hallands_B"],
    ("samso", "A"): ["tf88_samso_A", "tf84_samso_A"],
    ("fano", "A"): ["tf90a_fano_A", "o188a_fano_A", "fab92a_fano_A"],
    ("fano", "B"): ["tf92b_fano_B", "o192b_fano_B", "fabm90b_fano_B"],
}
ARCH = ["rusht", "cutt", "spiker", "sentry", "mirror"]


def arms(m, s):
    return ("head", "FIN", "FINA") if (m, s) == ("dovre", "A") else ("head", "FIN")


with open(os.path.join(out, "jobs_main.txt"), "w") as f:
    for m, s in SEATS:
        for p in PUPS[(m, s)]:
            for us in arms(m, s):
                if us != "head":
                    f.write("%s pup:%s %s %s 1\n" % (us, p, m, s))
    for seed in (1, 2):
        for m, s in SEATS:
            for o in ARCH:
                for us in arms(m, s):
                    f.write("%s %s %s %s %d\n" % (us, o, m, s, seed))
with open(os.path.join(out, "jobs_fresh.txt"), "w") as f:
    for seed in (7, 8):
        for m, s in SEATS:
            for o in ARCH:
                for us in arms(m, s):
                    f.write("%s %s %s %s %d\n" % (us, o, m, s, seed))
