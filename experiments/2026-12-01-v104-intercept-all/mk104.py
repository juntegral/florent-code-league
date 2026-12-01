"""v104 arms: a copy of the base upload folder (mkup.py of bots/v15 -> v75) with land.intercept MAPCFG overrides appended.
  python3 -I mk104.py BASEDIR OUTROOT ARM ...      (OUTROOT/ARM is (re)made)
Arms (docs/build-v104-intercept-all-2026-12-01.md):
  I  land.intercept (r2, 10, 3, 6) on every walkable / throw map, both seats (aland r2 64 as live; the others 50)
  H  I + healer first (sixth element h2 98: an enemy builder within r^2 98 of my core standing orthogonally beside a damaged
     enemy building is a target first; 98 = Chebyshev 7 on the diagonal, the p75 of Clankers' spikes' distance to our core,
     docs/build-v95-clankers-mines-2026-12-01.md 1.2)
The sealed maps (inari, oresund, varanger) are not touched."""
import os
import shutil
import sys

MAPS = ("aland", "andoya", "dovre", "fano", "gotland", "hallands", "heimaey", "lofoten", "samso", "senja", "sognefjord",
        "tjorn")
R2 = {"aland": 64}


def arm(name):
    h = (None, 98) if name == "H" else ()
    return {m: {"land.intercept": (R2.get(m, 50), 10, 3, 6) + h} for m in MAPS}


def text(name):
    s = "\n# v104 arm %s (experiments/2026-12-01-v104-intercept-all/mk104.py)\n" % name
    for m, o in arm(name).items():
        s += "MAPCFG[%r] = dict(MAPCFG.get(%r, {}), **%r)\n" % (m, m, o)
    return s


def main():
    base, out = sys.argv[1], sys.argv[2]
    for a in sys.argv[3:]:
        d = os.path.join(out, a)
        if os.path.exists(d):
            shutil.rmtree(d)
        shutil.copytree(base, d)
        open(os.path.join(d, "mapcfg.py"), "a").write(text(a))
        print(a, "ok")


main()
