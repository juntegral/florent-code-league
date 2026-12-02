#!/usr/bin/env python3
"""Paired local games for v145 (docs/build-v145-front-defense-2026-12-02.md): run143.py's game and counts (run140 extra:
esp / esen / lz / ti100 / mk140 marks; hl100 = my harvesters within Chebyshev 6 of my core block dead by r100) with the
v145 marks counted too (DL front.guard / race.detach / pocket.spike).
  python3 -I run145.py SCRATCH JOBS.txt OUT.jsonl [--par N] [--keep]   (job lines: US OPP MAP SEAT SEED, as run140)"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-12-02-v143-sognefjord-a-fable"))
import run143  # noqa: E402,F401  (patches run140.extra with hl100)
import run140  # noqa: E402
import run122  # noqa: E402

run140.MARKS = run140.MARKS + ("race.detach", "pocket.spike")

if __name__ == "__main__":
    run122.KEEP = True
    run122.play = run140.play
    run122.main()
