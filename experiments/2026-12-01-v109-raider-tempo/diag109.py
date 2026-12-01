#!/usr/bin/env python3
"""v109: games that keep their replays (for tle109.py). Usage: python3 -I diag109.py SCRATCH 'A_DIR B_DIR MAP SEED OUT' ...
(at most 2 at once; dirs relative to SCRATCH)."""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

FCODE = "/home/user/florent-code-league/.venv/bin/fcode"
MAPS = "/home/user/florent-code-league/maps"


def one(S, spec):
    a, b, m, seed, out = spec.split()
    rep = os.path.join(S, out + ".replay26")
    p = subprocess.run([FCODE, "run", os.path.join(S, a), os.path.join(S, b), os.path.join(MAPS, m + ".map26"), "--seed", seed,
                        "--tle", "10", "--json", "--replay", rep], capture_output=True, text=True)
    return out + " " + p.stdout[-200:]


S = sys.argv[1]
with ThreadPoolExecutor(2) as ex:
    for line in ex.map(lambda s: one(S, s), sys.argv[2:]):
        print(line, flush=True)
