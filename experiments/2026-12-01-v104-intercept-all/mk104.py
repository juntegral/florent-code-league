"""v104 arms: a copy of the base upload folder (mkup.py of bots/v15 -> v75) with land.intercept MAPCFG overrides appended.
  python3 -I mk104.py BASEDIR OUTROOT ARM ...      (OUTROOT/ARM is (re)made)
  python3 -I mk104.py --write ARM MAP:SEAT ...     (append the accepted cells to bots/v15/mapcfg.py; SEAT A, B or AB)
Arms (docs/build-v104-intercept-all-2026-12-01.md):
  I  land.intercept (r2, 10, 3, 6) on every walkable / throw map, both seats (aland r2 64 as live; the others 50)
  H  I + healer first (sixth element h2 98: an enemy builder within r^2 98 of my core standing orthogonally beside a damaged
     enemy building is a target first; 98 = Chebyshev 7 on the diagonal, the p75 of Clankers' spikes' distance to our core,
     docs/build-v95-clankers-mines-2026-12-01.md 1.2)
  X  healer only: (0, 10, 3, 6, None, 98) - r2 0, so a lingering builder alone is no target; only a builder standing
     orthogonally beside a damaged enemy building within r^2 98 of my core
The sealed maps (inari, oresund, varanger) are not touched."""
import os
import shutil
import sys

MAPS = ("aland", "andoya", "dovre", "fano", "gotland", "hallands", "heimaey", "lofoten", "samso", "senja", "sognefjord",
        "tjorn")
R2 = {"aland": 64}


def arm(name):
    if name == "X":
        return {m: {"land.intercept": (0, 10, 3, 6, None, 98)} for m in MAPS}
    h = (None, 98) if name == "H" else ()
    return {m: {"land.intercept": (R2.get(m, 50), 10, 3, 6) + h} for m in MAPS}


def text(name):
    s = "\n# v104 arm %s (experiments/2026-12-01-v104-intercept-all/mk104.py)\n" % name
    for m, o in arm(name).items():
        s += "MAPCFG[%r] = dict(MAPCFG.get(%r, {}), **%r)\n" % (m, m, o)
    return s


CORE = {"aland": ((3, 3), (27, 27)), "andoya": ((2, 5), (20, 5)), "dovre": ((2, 2), (27, 27)), "fano": ((3, 3), (11, 11)),
        "gotland": ((2, 2), (32, 32)), "hallands": ((1, 1), (28, 28)), "heimaey": ((3, 5), (21, 13)),
        "lofoten": ((1, 1), (25, 25)), "samso": ((3, 5), (21, 19)), "senja": ((18, 3), (18, 21)),
        "sognefjord": ((2, 11), (32, 11)), "tjorn": ((3, 13), (17, 13))}   # (seat A, seat B) core tiles, mapid_build.board


def write(name, cells):
    ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
    s = "\n# v104 arm %s, accepted cells %s (experiments/2026-12-01-v104-intercept-all/mk104.py,\n" % (name, " ".join(cells))
    s += "# docs/build-v104-intercept-all-2026-12-01.md): land.intercept per map and seat.\n"
    for c in cells:
        m, seats = c.split(":")
        v = arm(name)[m]["land.intercept"]
        seat = None if seats == "AB" else CORE[m][0 if seats == "A" else 1]
        v = v[:4] + (seat,) + v[5:]
        s += "MAPCFG[%r] = dict(MAPCFG.get(%r, {}), **%r)\n" % (m, m, {"land.intercept": v})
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
