#!/usr/bin/env python3
"""v126 arms: copy BASE (an upload-shaped folder, e.g. SCRATCH/up/v75) to SCRATCH/up/<ARM> and append the arm's MAPCFG
lines to its mapcfg.py.  python3 -I mk126.py BASE OUTDIR ARM [ARM...]"""
import hashlib
import os
import shutil
import sys

ARMS = {
    # Z: the seat-A v110 guard (+ track.share, track.word free) mirrored to seat B (core (11,11)).
    "Z": ['MAPCFG["fano@11,11"] = dict(MAPCFG.get("fano@11,11", {}), **{"guard.zone": (100, 6, 30, 4, 2, 3, 2, 0), '
          '"track.share": (100, 3), "track.word": "free"})'],
    # I: land.intercept on seat B, a foe standing still two turns within r2 64 (v121 form), armed by r14.
    "I": ['MAPCFG["fano@11,11"] = dict(MAPCFG.get("fano@11,11", {}), **{"land.intercept": '
          '(64, 150, 3, 6, (11, 11), None, 0, 14, 1)})'],
    # N: seat B land.mines (v70 TF list) cut to its one killing tile (8,8) (TF's r0 builder dies there at r7 in every
    #    server game since v75); builder 0 is free from r5 (the other v70 tiles: TF walks round them; (11,4) / (12,5)
    #    hold 2 of the 3 open neighbours of the Ti ore (11,5) - the seat-A mirror of the (4,10) harvester).
    "N": ['MAPCFG["fano"] = dict(MAPCFG["fano"], **{"land.mines": (400, ((11, 11), ((8, 8),)), ((3, 3), ((4, 11), '
          '(5, 11), (6, 11), (3, 10), (3, 9), (7, 1), (6, 1), (9, 1), (5, 1)), {"n": 3, "trig": (20, 36)}))})'],
    # F: land.intercept on seat B armed only by a foe seen within r2 36 of my core by r3 (only a builder thrown at r2
    #    can be there: Fable's r0 builder lands (9,8) r2 in 4/4 server games; walkers are 7+ tiles out at r3), still.
    "F": ['MAPCFG["fano@11,11"] = dict(MAPCFG.get("fano@11,11", {}), **{"land.intercept": '
          '(36, 150, 3, 6, (11, 11), None, 0, 3, 1)})'],
    # F2: as F without `still` (a foe within Chebyshev 1 of a tile seen last turn).
    "F2": ['MAPCFG["fano@11,11"] = dict(MAPCFG.get("fano@11,11", {}), **{"land.intercept": '
           '(36, 150, 3, 6, (11, 11), None, 0, 3)})'],
    # L: seat B land.mines with Fable's r2 landing tile (9,8) first; builder 0 spawned on (10,10) (the one ring tile two
    #    steps from an orthogonal neighbour of (9,8)).
    "L": ['MAPCFG["fano"] = dict(MAPCFG["fano"], **{"land.mines": (400, ((11, 11), ((9, 8), (8, 8), (11, 4), (12, 5), '
          '(13, 10), (14, 8), (8, 12), (11, 14), (14, 14)), {"spawn": ((0, (10, 10)),)}), ((3, 3), ((4, 11), '
          '(5, 11), (6, 11), (3, 10), (3, 9), (7, 1), (6, 1), (9, 1), (5, 1)), {"n": 3, "trig": (20, 36)}))})'],
}


def h(d):
    m = hashlib.sha256()
    for n in sorted(os.listdir(d)):
        if n.endswith(".py"):
            m.update(open(os.path.join(d, n), "rb").read())
    return m.hexdigest()[:16]


base, out = sys.argv[1], sys.argv[2]
for arm in sys.argv[3:]:
    lines = []
    for part in arm.split("+"):
        lines += ARMS[part]
    dst = os.path.join(out, arm)
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(base, dst)
    with open(os.path.join(dst, "mapcfg.py"), "a") as f:
        f.write("\n# v126 arm %s (experiments/2026-12-01-v126-fano-rush/mk126.py)\n" % arm + "\n".join(lines) + "\n")
    print(arm, dst, h(dst))
