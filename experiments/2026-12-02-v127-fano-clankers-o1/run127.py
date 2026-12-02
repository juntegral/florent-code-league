#!/usr/bin/env python3
"""run126.py (fixed puppets that walk over their own mines, mineaware / spikeaware passed) with this folder's puppets
(Coreflood seat B, Pantheon seat A) looked up first.
  python3 -I run127.py SCRATCH JOBS.txt OUT.jsonl [--par N] [--keep]"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-12-01-v126-fano-rush"))
import run126  # noqa: E402

run126.run122.R.PUPS.insert(0, "experiments/2026-12-02-v127-fano-clankers-o1/puppets")

if __name__ == "__main__":
    run126.run122.main()
