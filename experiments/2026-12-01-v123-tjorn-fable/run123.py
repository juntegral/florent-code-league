#!/usr/bin/env python3
"""Paired local games for v123: experiments/2026-12-01-v122-sognefjord-tf/run122.py with this folder's puppets first.
  python3 -I run123.py SCRATCH JOBS.txt OUT.jsonl [--par N] [--keep]   (job lines: US OPP MAP SEAT SEED, as run122)"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-12-01-v122-sognefjord-tf"))
import run122  # noqa: E402

for _d in ("experiments/2026-11-30-v80-tjorn/puppets", "experiments/2026-12-01-v107-deny/puppets",
           "experiments/2026-12-01-v116-ti-hoard/puppets", "experiments/2026-12-01-v123-tjorn-fable/puppets"):
    run122.R.PUPS.insert(0, _d)

if __name__ == "__main__":
    run122.main()
