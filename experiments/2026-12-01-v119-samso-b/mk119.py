"""v119 arms (docs/build-v119-samso-b-clankers-2026-12-01.md): a copy of the base upload folder (mkup.py of bots/v15 ->
v75) with MAPCFG seat-key overrides appended.
  python3 -I mk119.py BASEDIR OUTROOT ARM SPEC
    SPEC  "map:seat=name[+name...],map:seat=..." with names:
            gz    guard.zone (100, 6, 30, 4, 2, 3, 2, 0, 1)   (v117 line-safe guard)
            ts    track.share (100, 3)
            ts2   track.share (r2, 3, "still") + land.intercept (r2, 10, 3, 6, core)   (v112 A2s; r2 64 on aland, else 50)
            free  track.word "free"   (v119: the shared intruder never displaces a reported turret)
          "-" = no override (the base)."""
import os
import shutil
import sys

CORE = {"aland": ((3, 3), (27, 27)), "andoya": ((2, 5), (20, 5)), "dovre": ((2, 2), (27, 27)), "fano": ((3, 3), (11, 11)),
        "gotland": ((2, 2), (32, 32)), "hallands": ((1, 1), (28, 28)), "heimaey": ((3, 5), (21, 13)),
        "lofoten": ((1, 1), (25, 25)), "samso": ((3, 5), (21, 19)), "senja": ((18, 3), (18, 21)),
        "sognefjord": ((2, 11), (32, 11)), "tjorn": ((3, 13), (17, 13))}   # (seat A, seat B), as mk117.py


def vals(m, c, names):
    r2 = 64 if m == "aland" else 50
    o = {}
    for n in names:
        if n == "gz":
            o["guard.zone"] = (100, 6, 30, 4, 2, 3, 2, 0, 1)
        elif n == "ts":
            o["track.share"] = (100, 3)
        elif n == "ts2":
            o["track.share"] = (r2, 3, "still")
            o["land.intercept"] = (r2, 10, 3, 6, c)
        elif n == "free":
            o["track.word"] = "free"
        else:
            raise SystemExit("unknown " + n)
    return o


def main():
    base, out, arm, spec = sys.argv[1:5]
    d = os.path.join(out, arm)
    shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(base, d)
    s = "\n# v119 arm %s (experiments/2026-12-01-v119-samso-b/mk119.py)\n" % arm
    if spec != "-":
        for it in spec.split(","):
            cell, names = it.split("=")
            m, seat = cell.split(":")
            c = CORE[m][0 if seat == "A" else 1]
            k = "%s@%d,%d" % (m, c[0], c[1])
            s += "MAPCFG[%r] = dict(MAPCFG.get(%r, {}), **%r)\n" % (k, k, vals(m, c, names.split("+")))
    open(os.path.join(d, "mapcfg.py"), "a").write(s)
    print(arm, s.strip().splitlines()[1:])


if __name__ == "__main__":
    main()
