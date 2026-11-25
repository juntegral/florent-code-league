#!/usr/bin/env python3
"""Scene check (experiments/2026-11-25-hyp-build): what stands on the given tiles each round of a replay (kind, HP, team)
from tools/replay/branch.py state_rows, printed when it changes.
  python3 -I tile_track.py REPLAY X,Y[;X,Y...] FROM TO"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "replay"))
import branch  # noqa: E402


def main():
    rows, _ = branch.state_rows(sys.argv[1])
    tiles = ["(%s)" % t.replace(",", ", ") for t in sys.argv[2].split(";")]
    lo, hi = int(sys.argv[3]), int(sys.argv[4])
    last = {}
    for r in range(lo, min(hi, len(rows) - 1) + 1):
        for t in tiles:
            here = sorted((s[0], s[2], s[4]) for s in rows[r]["ents"].values() if s[1] == t)
            if here != last.get(t):
                print("r%-4d %-9s %s" % (r, t, here))
                last[t] = here


if __name__ == "__main__":
    main()
