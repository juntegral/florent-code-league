#!/usr/bin/env python3
"""Arms for v145 (docs/build-v145-front-defense-2026-12-02.md): copy an upload-shaped folder (mkup.py output) and append
MAPCFG lines to its mapcfg.py.
  python3 -I mk145.py SRC_FOLDER OUT_DIR ARM [ARM ...]
Arms:
  A    front.auto + front.fill 4 on every combat seat but sognefjord A (v143's listed guard stays there, fill 0)
  Ag   front.auto only (no fill)
  D    race.detach (2, 1) on every combat map
  P    tjorn pocket "walk" + "pre" on both seats (A: (6,11) (6,9) from (5,12); B: mirror (15,11) (15,9) from (16,12))
  ALL  A + D + P
  off  the folder as it is (the switches stay off)"""
import os
import shutil
import sys

COMBAT = ("aland", "andoya", "dovre", "fano", "gotland", "hallands", "heimaey", "lofoten", "samso", "senja",
          "sognefjord", "tjorn")

LINES = {
    "A": ["for _m in %r:" % (COMBAT,),
          "    MAPCFG[_m] = dict(MAPCFG.get(_m, {}), **{'front.auto': {}, 'front.fill': 4})",
          "MAPCFG['sognefjord@2,11'] = dict(MAPCFG['sognefjord@2,11'], **{'front.fill': 4})"],
    "Ag": ["for _m in %r:" % (COMBAT,),
           "    MAPCFG[_m] = dict(MAPCFG.get(_m, {}), **{'front.auto': {}})"],
    "D": ["for _m in %r:" % (COMBAT,),
          "    MAPCFG[_m] = dict(MAPCFG.get(_m, {}), **{'race.detach': (2, 1)})"],
    "P": ["MAPCFG['tjorn@3,13'] = dict(MAPCFG.get('tjorn@3,13', {}), **{'pocket.spike': (4, (5, 12), None, (7, 10), (8, 10),"
          " {'walk': ((6, 11), (6, 9)), 'by': 30, 'pre': True})})",
          "MAPCFG['tjorn@17,13'] = dict(MAPCFG.get('tjorn@17,13', {}), **{'pocket.spike': (1, (16, 12), None, (14, 10),"
          " (13, 10), {'walk': ((15, 11), (15, 9)), 'by': 30, 'pre': True})})"],
    # reconnect "dead" on the two seats where reconnect is on (dovre B, samso B)
    "R": ["for _k in ('dovre@27,27', 'samso@21,19'):",
          "    MAPCFG[_k] = dict(MAPCFG.get(_k, {}), **{'reconnect.on': (99, 60, 1, 1)})"],
    # two guards on the scripted (race) seats
    "N2": ["for _m in ('aland', 'gotland', 'hallands', 'lofoten', 'tjorn', 'sognefjord'):",
           "    MAPCFG[_m] = dict(MAPCFG.get(_m, {}), **{'front.auto': {'n': 2}})"],
}
LINES["ALL"] = LINES["A"] + LINES["D"] + LINES["P"]
LINES["off"] = []


def main():
    src, out, arms = sys.argv[1], sys.argv[2], sys.argv[3:]
    for arm in arms:
        parts = arm.split("+")
        d = os.path.join(out, arm)
        shutil.rmtree(d, ignore_errors=True)
        shutil.copytree(src, d)
        extra = []
        for p in parts:
            extra += LINES[p]
        with open(os.path.join(d, "mapcfg.py"), "a") as f:
            f.write("\n# v145 arm %s (mk145.py)\n" % arm + "\n".join(extra) + "\n")
        print(arm, len(extra))


if __name__ == "__main__":
    main()
