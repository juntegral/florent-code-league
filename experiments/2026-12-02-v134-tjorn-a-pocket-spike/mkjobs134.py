#!/usr/bin/env python3
"""v134 job files (lines `US OPP MAP SEAT SEED`, run134.py), most needed first (the box is shared: 2 games at once, about
100 s a game).  python3 -I mkjobs134.py OUTDIR
jobs_v134.txt: base v75 / arm W1 paired on tjorn A - the TF puppets (tf81a tf84a tf92a tf93a) and SENTRY (the TF-like
thrower archetype that flipped v129) seeds 1-6; RUSHT, CUTT, mirror, SPIKER and the Fable / O(1) / Clankers tjorn A
puppets seeds 1-3 (no enemy on (7,10)/(8,10) by r30 in their base games: the walker cannot start, so the pair is the
same game - checked, not assumed); identity checks seed 1 (tjorn B, other maps).
jobs_fresh134.txt: v75 / W1 seeds 7-12 against the TF puppets, SENTRY, RUSHT and CUTT."""
import os
import sys

out = sys.argv[1]
TF = ["pup:tf81a_tjorn_A", "pup:tf84a_tjorn_A", "pup:tf92a_tjorn_A", "pup:tf93a_tjorn_A", "sentry"]
REST = ["rusht", "cutt", "mirror", "spiker", "pup:fab88a_tjorn_A", "pup:o188a_tjorn_A", "pup:clk92a_tjorn_A"]
SAME = [("rusht", "tjorn", "B"), ("pup:tf92b_tjorn_B", "tjorn", "B"), ("pup:fab92b_tjorn_B", "tjorn", "B"),
        ("cutt", "sognefjord", "A"), ("rusht", "fano", "B")]


def pair(f, o, m, s, seed):
    for us in ("v75", "W1"):
        f.write("%s %s %s %s %d\n" % (us, o, m, s, seed))


with open(os.path.join(out, "jobs_v134.txt"), "w") as f:
    for seed in range(1, 7):
        for o in TF:
            pair(f, o, "tjorn", "A", seed)
        if seed <= 3:
            for o in REST:
                pair(f, o, "tjorn", "A", seed)
    for o, m, s in SAME:
        pair(f, o, m, s, 1)
with open(os.path.join(out, "jobs_fresh134.txt"), "w") as f:
    for seed in range(7, 13):
        for o in TF + ["rusht", "cutt"]:
            pair(f, o, "tjorn", "A", seed)
