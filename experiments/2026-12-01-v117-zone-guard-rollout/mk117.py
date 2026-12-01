"""v117 arms: a copy of the base upload folder (mkup.py of bots/v15 -> v75) with guard.zone + track.share MAPCFG overrides
appended for the named cells (docs/build-v117-zone-guard-rollout-2026-12-01.md).
  python3 -I mk117.py BASEDIR OUTROOT ARM CELLS [SRC]
    ARM    the folder name made under OUTROOT (remade)
    CELLS  comma list of map:seat (e.g. tjorn:A,dovre:B) that get the guard; "-" = none (a code-only arm)
    SRC    optional bots/v15 copy whose zguard.py is copied in (the line-safe guard of this build); "-" = none
  env SAFE117=1: guard.zone = SAFE (the v117 line-safe guard; needs a folder built from the v117 code)
  env NOTRK117=map:seat,...: those cells get guard.zone only (their MAPCFG track.share stays, e.g. v112's (50, 3, "still"))
  env X117="key|setting|literal;..." appends MAPCFG[key][setting] = literal (e.g. "samso@3,5|land.intercept|False": the
  v110-time samso A base without the v108 intercept, to re-measure v110's TF-puppet gain)
The value is v110's Z13 / Z14 (the fano A upload): guard.zone (100, 6, 30, 4, 2, 3, 2, 0), track.share (100, 3)."""
import os
import shutil
import sys

CORE = {"aland": ((3, 3), (27, 27)), "andoya": ((2, 5), (20, 5)), "dovre": ((2, 2), (27, 27)), "fano": ((3, 3), (11, 11)),
        "gotland": ((2, 2), (32, 32)), "hallands": ((1, 1), (28, 28)), "heimaey": ((3, 5), (21, 13)),
        "lofoten": ((1, 1), (25, 25)), "samso": ((3, 5), (21, 19)), "senja": ((18, 3), (18, 21)),
        "sognefjord": ((2, 11), (32, 11)), "tjorn": ((3, 13), (17, 13))}   # (seat A, seat B), v104 mk104.py
VAL = {"guard.zone": (100, 6, 30, 4, 2, 3, 2, 0), "track.share": (100, 3)}
SAFE = (100, 6, 30, 4, 2, 3, 2, 0, 1)    # v117: the ninth element 1 = the line-safe guard (zguard._safe)


def text(arm, cells):
    s = "\n# v117 arm %s (experiments/2026-12-01-v117-zone-guard-rollout/mk117.py)\n" % arm
    for cell in cells:
        m, seat = cell.split(":")
        c = CORE[m][0 if seat == "A" else 1]
        k = "%s@%d,%d" % (m, c[0], c[1])
        v = dict(VAL, **{"guard.zone": SAFE}) if os.environ.get("SAFE117") else VAL
        if cell in os.environ.get("NOTRK117", "").split(","):
            v = {"guard.zone": v["guard.zone"]}     # keep the seat's own track.share (v112 "still" cells)
        s += "MAPCFG[%r] = dict(MAPCFG.get(%r, {}), **%r)\n" % (k, k, v)
    return s


def main():
    base, out, arm, cells = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
    src = sys.argv[5] if len(sys.argv) > 5 and sys.argv[5] != "-" else None
    d = os.path.join(out, arm)
    shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(base, d)
    if src:
        shutil.copy(os.path.join(src, "zguard.py"), os.path.join(d, "zguard.py"))
    cl = [] if cells == "-" else cells.split(",")
    if cl:
        open(os.path.join(d, "mapcfg.py"), "a").write(text(arm, cl))
    for it in filter(None, os.environ.get("X117", "").split(";")):
        k, n, v = it.split("|")
        open(os.path.join(d, "mapcfg.py"), "a").write("MAPCFG[%r] = dict(MAPCFG.get(%r, {}), **{%r: %s})\n" % (k, k, n, v))
    print(arm, d, cl)


if __name__ == "__main__":
    main()
