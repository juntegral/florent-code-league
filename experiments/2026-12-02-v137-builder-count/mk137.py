"""v137 arm folders: a mkup.py v75 folder of the head (bots.siege present, off) with MAPCFG lines appended.

Usage: python3 -I mk137.py SRC_V75_DIR OUT_PARENT ARM [ARM ...]
Arms:
  S3   dovre (both seats) bots.siege = 3
  S3A  dovre seat A only;  S3B  dovre seat B only
  SALL bots.siege = 3 on every MAPCFG map without a race order (identity / reach check only)
"""
import os
import shutil
import sys

LINES = {
    "S3": 'MAPCFG["dovre"] = dict(MAPCFG.get("dovre", {}), **{"bots.siege": 3})\n',
    "S3A": 'MAPCFG["dovre@2,2"] = dict(MAPCFG.get("dovre@2,2", {}), **{"bots.siege": 3})\n',
    "S3B": 'MAPCFG["dovre@27,27"] = dict(MAPCFG.get("dovre@27,27", {}), **{"bots.siege": 3})\n',
    "SALL": 'for _m in list(MAPCFG):\n    MAPCFG[_m] = dict(MAPCFG[_m], **{"bots.siege": 3})\n',
}


def main():
    src, out = sys.argv[1], sys.argv[2]
    for arm in sys.argv[3:]:
        dst = os.path.join(out, arm)
        shutil.rmtree(dst, ignore_errors=True)
        shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__"))
        with open(os.path.join(dst, "mapcfg.py"), "a") as f:
            f.write("\n# v137 arm %s (experiments/2026-12-02-v137-builder-count/mk137.py)\n" % arm)
            f.write(LINES[arm])
        print(arm, dst)


if __name__ == "__main__":
    main()
