#!/usr/bin/env python3
"""v140 arms: copies of an upload-shaped base folder (mkup.py --src bots/v15 -> v75) with MAPCFG lines appended to its
mapcfg.py (docs/build-v140-landing-zone-2026-12-02.md 4). The base is the branch head before v140 (live: v122 sognefjord A
mine, v123 tjorn B mine; samso A v121 / sognefjord B v133 held as comments).
  python3 -I mk140.py BASEDIR OUTROOT ARM [ARM ...]      (writes OUTROOT/ARM)"""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ARMS = {
    # sognefjord A (core (2,11))
    "nomA": 'MAPCFG["sognefjord@2,11"] = {k: v for k, v in MAPCFG["sognefjord@2,11"].items() if k != "race.alt"}\n',
    "icA": 'MAPCFG["sognefjord@2,11"] = dict(MAPCFG["sognefjord@2,11"], **{"land.intercept": (53, 150, 3, 6, (2, 11), None, 0, 12)})\n',
    "snA": 'MAPCFG["sognefjord@2,11"] = dict(MAPCFG["sognefjord@2,11"], **{"lau.snatch": (6, 20, 2)})\n',
    # tjorn B (core (17,13))
    "nomTB": 'MAPCFG["tjorn@17,13"] = {k: v for k, v in MAPCFG["tjorn@17,13"].items() if k != "race.alt"}\n',
    "icTB": 'MAPCFG["tjorn@17,13"] = dict(MAPCFG["tjorn@17,13"], **{"land.intercept": (45, 150, 3, 6, (17, 13), None, 0, 8)})\n',
    "snTB": 'MAPCFG["tjorn@17,13"] = dict(MAPCFG["tjorn@17,13"], **{"lau.snatch": (6, 20, 2)})\n',
    "ic18A": 'MAPCFG["sognefjord@2,11"] = dict(MAPCFG["sognefjord@2,11"], **{"land.intercept": (53, 150, 3, 6, (2, 11), None, 0, 18)})\n',
    "icB": 'MAPCFG["sognefjord@32,11"] = dict(MAPCFG.get("sognefjord@32,11", {}), **{"land.intercept": (53, 150, 3, 6, (32, 11), None, 0, 16)})\n',
    "eA": 'MAPCFG["sognefjord@2,11"] = dict(MAPCFG["sognefjord@2,11"], **{"race.alt": "v140e"})\n',
    "m2A": 'MAPCFG["sognefjord@2,11"] = dict(MAPCFG["sognefjord@2,11"], **{"race.alt": "v140"})\n',
    # sognefjord B (core (32,11)): the held v133 GS4 lines, and the off v122 seat-B mine
    "v133B": ('_TR133 = MAPCFG["sognefjord"]["throw.raid"]\n'
              'MAPCFG["sognefjord@32,11"] = dict(MAPCFG.get("sognefjord@32,11", {}), **{"throw.raid": _TR133[:3] + tuple('
              'e[:4] + (dict(e[4], deny=(46, (("b", 16, 10, (15, 10)), ("b", 15, 11, (15, 10)), ("b", 15, 12, (15, 13)), '
              '("b", 16, 13, (15, 13)))), deny_gate=(16, "spike")),) if tuple(e[0]) == (32, 11) else e '
              'for e in _TR133[3:])})\n'),
    "v122B": 'MAPCFG["sognefjord@32,11"] = dict(MAPCFG.get("sognefjord@32,11", {}), **{"race.alt": "v122"})\n',
    # samso A (core (3,5)): the held v121 line; v121A2 = + a second landing mine (9,11)
    "v121A": ("MAPCFG['samso@3,5'] = dict(MAPCFG.get('samso@3,5', {}), **{'land.ring': (8, ((3, 5), ((9, 10, 'm'),), "
              "{'n': 0, 'orth': True})), 'land.mines': (1000, ((3, 5), ((8, 11), (9, 4), (10, 4), (11, 4), (7, 6), (5, 8), "
              "(6, 5), (8, 1), (7, 1), (9, 1), (8, 0)), {'n': 3, 'order': True}), ((21, 19), ((17, 17), (18, 13), (18, 14), "
              "(18, 21), (18, 20), (19, 20), (24, 18), (20, 17), (22, 15)), {'n': 2})), 'land.intercept': (64, 150, 3, 6, "
              "(3, 5), None, 0, 14, 1)})\n"),
}
ARMS["v121Ans"] = ARMS["v121A"].replace("(3, 5), None, 0, 14, 1)", "(3, 5), None, 0, 14)")   # v121 without `still`
ARMS["v121A2"] =ARMS["v121A"].replace("((9, 10, 'm'),)", "((9, 10, 'm'), (9, 11, 'm'))")


def main():
    base, root = sys.argv[1], sys.argv[2]
    for arm in sys.argv[3:]:
        dst = os.path.join(root, arm)
        shutil.rmtree(dst, ignore_errors=True)
        shutil.copytree(base, dst)
        code = "".join(ARMS[a] for a in arm.split("+"))
        with open(os.path.join(dst, "mapcfg.py"), "a") as f:
            f.write("\n# v140 arm %s (experiments/2026-12-02-v140-landing-zone/mk140.py)\n" % arm + code)
        print(arm, dst)


if __name__ == "__main__":
    main()
