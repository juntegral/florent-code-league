#!/usr/bin/env python3
"""Finish a rungames.py grid whose run was stopped from outside (on 2026-11-21/22 the grid runs ended early without an
error line while other agents' jobs ran on this machine: a_eco after 18 of 28 games, s_games after 161 of 420). Reads
every OUT*.jsonl of the grid, runs the missing games into the next OUT_rN.jsonl (rungames.py, same environment), and
repeats until none is missing (at most 8 rounds).
  python3 -I resume.py OUT.jsonl BOTS_A BOTS_B MAPS SEEDS"""
import glob
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
out = sys.argv[1]
grid = sys.argv[2:6]
base = out[:-len(".jsonl")]
for n in range(1, 9):
    have = set()
    for f in [out] + sorted(glob.glob(base + "_r*.jsonl")):
        if os.path.exists(f):
            for l in open(f):
                try:
                    r = json.loads(l)
                except ValueError:
                    continue
                have.add((r["a"], r["b"], r["map"], r["seed"]))
    A, B, M, S = (x.split(",") for x in grid)
    miss = []
    for m in M:
        for s in S:
            for a in A:
                for b in B:
                    for spec in ((a, b, m, int(s)), (b, a, m, int(s))):
                        if spec not in have and spec not in miss:
                            miss.append(spec)
    print("%s: round %d, missing %d" % (out, n, len(miss)))
    sys.stdout.flush()
    if not miss:
        break
    k = 1
    while os.path.exists("%s_r%d.jsonl" % (base, k)):
        k += 1
    with open("%s_r%d.txt" % (base, k), "w") as fo:
        subprocess.run([sys.executable, "-I", os.path.join(HERE, "rungames.py"), "%s_r%d.jsonl" % (base, k)] +
                       ["%s,%s,%s,%d" % x for x in miss], cwd=ROOT, stdout=fo)
