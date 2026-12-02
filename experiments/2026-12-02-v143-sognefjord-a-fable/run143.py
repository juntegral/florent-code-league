#!/usr/bin/env python3
"""Paired local games for v143 (docs/build-v143-sognefjord-a-fable-2026-12-02.md): run140.py's game and counts plus
  hl100 = my harvesters within Chebyshev 6 of my core block that died by r100,
  mk140 also counts the v143 DL marks (front.guard ...).
  python3 -I run143.py SCRATCH JOBS.txt OUT.jsonl [--par N] [--keep]   (job lines: US OPP MAP SEAT SEED, as run140)"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-12-02-v140-landing-zone"))
import run140  # noqa: E402
import run122  # noqa: E402

run140.MARKS = run140.MARKS + ("front.guard",)
_extra = run140.extra


def extra(rep, seat):
    d = _extra(rep, seat)
    dd = run140._R.D.decode(rep, with_entities=True)
    cores = {c["team"]: tuple(c["pos"]) for c in dd["header"]["cores"]}
    M = cores[seat]
    T = len(dd["rounds"])
    n = 0
    for lf in dd["lifetimes"]:
        if lf["team"] != seat or lf["kind"] != "harvester":
            continue
        died = lf.get("died")
        if died is None or died > 100 or died >= T - 1:
            continue
        if run140._cheb_core(M, lf["x"], lf["y"]) <= 6:
            n += 1
    d["hl100"] = n
    return d


run140.extra = extra

if __name__ == "__main__":
    run122.KEEP = True
    run122.play = run140.play
    run122.main()
