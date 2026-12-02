#!/usr/bin/env python3
"""v143 arms: copies of an upload-shaped folder of this branch (mkup.py --src bots/v15 -> v75) with MAPCFG lines appended
(docs/build-v143-sognefjord-a-fable-2026-12-02.md). In the first two batches the source folder's sognefjord A cell had
front.guard on with race.alt "v140" (arm G); the final cell (front.guard + race.alt "v143w") is GW.
  G    the folder as built
  off  front.guard off, race.alt "v140" (the seat before v143: must play the base's games)
  W    front.guard off, race.alt "v143w" (the order's builder 0 walls (7,11) r8 / (7,12) r10; no guard)
  GW   front.guard on and race.alt "v143w"
  python3 -I mk143.py SRCDIR OUTROOT ARM [ARM ...]      (writes OUTROOT/ARM)"""
import os
import shutil
import sys

K = 'MAPCFG["sognefjord@2,11"]'
OFF = K + ' = dict({k: v for k, v in ' + K + '.items() if k != "front.guard"}, **{"race.alt": "v140"})\n'
ARMS = {
    "G": "",
    "off": OFF,
    "W": OFF + K + ' = dict(' + K + ', **{"race.alt": "v143w"})\n',
    "GW": K + ' = dict(' + K + ', **{"race.alt": "v143w"})\n',
}


def main():
    src, root = sys.argv[1], sys.argv[2]
    for arm in sys.argv[3:]:
        name, _, extra = arm.partition("=")
        dst = os.path.join(root, name)
        shutil.rmtree(dst, ignore_errors=True)
        shutil.copytree(src, dst)
        code = "".join(ARMS[a] for a in (extra or name).split("+"))
        with open(os.path.join(dst, "mapcfg.py"), "a") as f:
            f.write("\n# v143 arm %s (experiments/2026-12-02-v143-sognefjord-a-fable/mk143.py)\n" % arm + code)
        print(name, dst)


if __name__ == "__main__":
    main()
