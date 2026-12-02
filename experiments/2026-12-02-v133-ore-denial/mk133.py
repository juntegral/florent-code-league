#!/usr/bin/env python3
"""v133 arms: copy SCRATCH/up/<base> (an upload-shaped folder of this branch, deny off) to SCRATCH/up/<arm> and append the
arm's MAPCFG line to its mapcfg.py. With --print, print the line only (what goes into bots/v15/mapcfg.py).
Usage: python3 -I mk133.py SCRATCH BASE ARM... | --print ARM"""
import os
import shutil
import sys

# seat B of sognefjord (our core (32,11)): TF's (seat A) pit-edge voltium ores and its second-ring titanium ores
V_B = (("b", 15, 11), ("b", 16, 10), ("b", 15, 12), ("b", 16, 13))
TI_B = (("b", 9, 6), ("b", 8, 6), ("b", 9, 17), ("b", 8, 17))
SPLIT_B = (("b", 16, 10), ("b", 16, 13), ("s", 14, 12))      # the user's split: barriers our side, a spike their side
V_A = (("b", 20, 12), ("b", 19, 13), ("b", 20, 11), ("b", 19, 10))

ARMS = {
    "B4": ("sognefjord@32,11", (32, 11), (46, V_B)),
    "B8": ("sognefjord@32,11", (32, 11), (90, V_B + TI_B)),
    "SB": ("sognefjord@32,11", (32, 11), (46, SPLIT_B)),
    "A4": ("sognefjord@2,11", (2, 11), (46, V_A)),
}


def line(arm):
    key, core, deny = ARMS[arm]
    return ('_TR133 = MAPCFG["sognefjord"]["throw.raid"]\n'
            'MAPCFG[%r] = dict(MAPCFG.get(%r, {}), **{"throw.raid": _TR133[:3] + tuple(\n'
            '    e[:4] + (dict(e[4], deny=%r),) if tuple(e[0]) == %r else e for e in _TR133[3:])})\n'
            % (key, key, deny, core))


def main():
    if sys.argv[1] == "--print":
        print(line(sys.argv[2]), end="")
        return
    S, base = sys.argv[1], sys.argv[2]
    for arm in sys.argv[3:]:
        dst = os.path.join(S, "up", arm)
        shutil.rmtree(dst, ignore_errors=True)
        shutil.copytree(os.path.join(S, "up", base), dst)
        with open(os.path.join(dst, "mapcfg.py"), "a") as f:
            f.write("\n# v133 arm %s\n" % arm + line(arm))
        print(arm, dst)


if __name__ == "__main__":
    main()
