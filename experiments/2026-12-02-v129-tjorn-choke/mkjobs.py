#!/usr/bin/env python3
"""Job lists for run129.py (tf90a_tjorn_A left out: its games equal tf92a_tjorn_A's, res_main seed 1).  python3 -I mkjobs.py OUT.txt SEEDS SEATS ARM [ARM...]   (SEEDS like 1-6; SEATS A, B or AB;
ARM v75 = the base). Every arm plays the tjorn puppets of this folder whose seat is listed and the archetypes (rusht,
cutt, mirror, spiker, sentry) on the listed seats."""
import sys

PUPS = ["tf92a_tjorn_A", "tf84a_tjorn_A", "tf81a_tjorn_A", "tf93a_tjorn_A", "fab88a_tjorn_A",
        "o188a_tjorn_A", "clk92a_tjorn_A", "tf92b_tjorn_B", "tf90b_tjorn_B", "fab92b_tjorn_B", "o193b_tjorn_B",
        "clk93b_tjorn_B"]
ARCH = ["rusht", "cutt", "mirror", "spiker", "sentry"]

out, seeds, seats, arms = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
a, b = (int(x) for x in seeds.split("-"))
with open(out, "w") as f:
    for seed in range(a, b + 1):
        for p in PUPS:
            if p[-1] in seats:
                for u in arms:
                    f.write("%s pup:%s tjorn %s %d\n" % (u, p, p[-1], seed))
        for o in ARCH:
            for st in seats:
                for u in arms:
                    f.write("%s %s tjorn %s %d\n" % (u, o, st, seed))
