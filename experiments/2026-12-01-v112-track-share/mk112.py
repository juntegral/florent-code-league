"""v112 arms: a copy of the base upload folder (mkup.py of bots/v15 -> v75) with MAPCFG overrides appended.
  python3 -I mk112.py BASEDIR OUTROOT ARM ...      (OUTROOT/ARM is (re)made)
  python3 -I mk112.py --write ARM MAP:SEAT ...     (append the accepted cells to bots/v15/mapcfg.py; SEAT A or B)
Arms (docs/build-v112-track-share-2026-12-01.md):
  A1  track.share (r2, 3) alone on every walkable / throw map (r2 = the land.intercept r2: aland 64, the others 50)
  A2  A1 + land.intercept (r2, 10, 3, 6) on every walkable / throw map, both seats (as v104 arm I)
  A1s / A2s / A4s  the same with track.share (r2, 3, "still"): land.intercept answers a board intruder only while it stands
      on one tile (foetrack.still), not any intruder seen two rounds in a row (foetrack.lingered)
The sealed maps (inari, oresund, varanger) are not touched. Both switches are per map (both seats); the seat a game is
played on is the cell. --write uses the seat key (map@x,y) so only that seat changes."""
import os
import shutil
import sys

MAPS = ("aland", "andoya", "dovre", "fano", "gotland", "hallands", "heimaey", "lofoten", "samso", "senja", "sognefjord",
        "tjorn")
R2 = {"aland": 64}
ZONE = (100, 6, 30, 4, 2, 3, 2, 0)   # guard.zone = v110 Z8/Z10 values (experiments/2026-12-01-v110-zone-guard/mk110.py VAL)
CORE = {"aland": ((3, 3), (27, 27)), "andoya": ((2, 5), (20, 5)), "dovre": ((2, 2), (27, 27)), "fano": ((3, 3), (11, 11)),
        "gotland": ((2, 2), (32, 32)), "hallands": ((1, 1), (28, 28)), "heimaey": ((3, 5), (21, 13)),
        "lofoten": ((1, 1), (25, 25)), "samso": ((3, 5), (21, 19)), "senja": ((18, 3), (18, 21)),
        "sognefjord": ((2, 11), (32, 11)), "tjorn": ((3, 13), (17, 13))}   # (seat A, seat B), as mk104.py


def arm(name):
    out = {}
    for m in MAPS:
        r2 = R2.get(m, 50)
        o = {"track.share": (r2, 3, "still") if name.endswith("s") else (r2, 3)}
        if name.rstrip("s") in ("A2", "A4"):
            o["land.intercept"] = (r2, 10, 3, 6)
        if name.rstrip("s") == "A4":
            o["guard.zone"] = ZONE
        out[m] = o
    return out


def text(name):
    s = "\n# v112 arm %s (experiments/2026-12-01-v112-track-share/mk112.py)\n" % name
    for m, o in arm(name).items():
        s += "MAPCFG[%r] = dict(MAPCFG.get(%r, {}), **%r)\n" % (m, m, o)
    return s


def write(name, cells):
    ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
    s = "\n# v112 arm %s, accepted cells %s (experiments/2026-12-01-v112-track-share/mk112.py,\n" % (name, " ".join(cells))
    s += "# docs/build-v112-track-share-2026-12-01.md): track.share (+ land.intercept) on that map and seat only.\n"
    for c in cells:
        m, seat = c.split(":")
        xy = CORE[m][0 if seat == "A" else 1]
        k = "%s@%d,%d" % (m, xy[0], xy[1])
        o = dict(arm(name)[m])
        if "land.intercept" in o:
            o["land.intercept"] = o["land.intercept"] + (xy,)
        s += "MAPCFG[%r] = dict(MAPCFG.get(%r, {}), **%r)\n" % (k, k, o)
    open(os.path.join(ROOT, "bots", "v15", "mapcfg.py"), "a").write(s)
    print(s)


def main():
    if sys.argv[1] == "--write":
        write(sys.argv[2], sys.argv[3:])
        return
    base, out = sys.argv[1], sys.argv[2]
    for a in sys.argv[3:]:
        d = os.path.join(out, a)
        if os.path.exists(d):
            shutil.rmtree(d)
        shutil.copytree(base, d)
        open(os.path.join(d, "mapcfg.py"), "a").write(text(a))
        print(a, "ok")


main()
