"""v105 arms (docs/build-v105-heimaey-orth-sogn-h-2026-12-01.md): a copy of the base upload folder (mkup.py of bots/v15 ->
v75) with one MAPCFG line appended to its mapcfg.py.
  python3 -I mk105.py BASEDIR OUTROOT ARM ...        (OUTROOT/ARM is (re)made)
  python3 -I mk105.py --print ARM
Arms:
  HO  heimaey seat A land.ring as live (v94: core (3,5), corners (5,4) (2,7) (5,7) (2,4), mine (7,6)) + "orth": True
      (ring.py v101: build from / stand on an orthogonal neighbour only; the engine's can_build_spike / can_build_mine rule)
  SH  sognefjord seat A only (core (2,11)): land.intercept (50, 10, 3, 6, (2, 11), 98) = v104 arm H (healer first, h2 98)"""
import os
import shutil
import sys

ARMS = {
    "HO": {"heimaey": {"land.ring": (1000, ((3, 5), ((5, 4), (2, 7), (5, 7), (2, 4), (7, 6, "m")), {"orth": True}))}},
    # HO lost RUSHT seed 1 (r247 core, Ti collected 0 vs the base's W 4,560): four corners + mine by r32 leave no stock.
    # keep (ring.py v94): each ring build leaves the stock >= keep, so the economy builds first (the base's thrash paced it)
    "HOK2": {"heimaey": {"land.ring": (1000, ((3, 5), ((5, 4), (2, 7), (5, 7), (2, 4), (7, 6, "m")),
                                               {"orth": True, "keep": 200}))}},
    "HOK3": {"heimaey": {"land.ring": (1000, ((3, 5), ((5, 4), (2, 7), (5, 7), (2, 4), (7, 6, "m")),
                                               {"orth": True, "keep": 300}))}},
    # gate (ring.py v94): only once an enemy builder is seen within r2 50 of my core, by r30 (Pantheon's builder r8-13)
    "HOG": {"heimaey": {"land.ring": (1000, ((3, 5), ((5, 4), (2, 7), (5, 7), (2, 4), (7, 6, "m")),
                                              {"orth": True, "gate": 50, "gate_by": 30}))}},
    # all four lost RUSHT s1 with Ti 0 (HOG: the ring's r29-38 builds took the stock 256 -> 7 while builder 1's land.mines
    # spent the rest). "then" (ring.py v105): the r2 corner (5,4) as the base, the rest of the ring only from round R
    # (the base's second ring build: r31-39; its later corners r59-273). Needs bots/v15/ring.py copied in (copied below).
    "HOF60": {"heimaey": {"land.ring": (1000, ((3, 5), ((5, 4), (2, 7), (5, 7), (2, 4), (7, 6, "m")),
                                                {"orth": True, "then": 60}))}},
    "HOF120": {"heimaey": {"land.ring": (1000, ((3, 5), ((5, 4), (2, 7), (5, 7), (2, 4), (7, 6, "m")),
                                                 {"orth": True, "then": 120}))}},
    # HOF60 / HOF120 lost too (RUSHT s1 Ti 0 with only the r2 corner built). NR: no ring at all - is the base's heimaey A
    # win v RUSHT / the mirror carried by the ring builder's thrash (builder 0 kept by my core r3-31)?
    "NR": {"heimaey": {"land.ring": False}},
    "SH": {"sognefjord": {"land.intercept": (50, 10, 3, 6, (2, 11), 98)}},
    # SH lost SENTRY s6 where the base won, and SENTRY collected 17.4k against SH vs 12.0-16.4k against the base;
    # SI = v104 arm I on sognefjord A (no healer first): is the harm from h2?
    "SI": {"sognefjord": {"land.intercept": (50, 10, 3, 6, (2, 11))}},
}


def text(arm):
    s = "\n# v105 arm %s (experiments/2026-12-01-v105-heimaey-orth-sogn-h/mk105.py)\n" % arm
    for m, o in ARMS[arm].items():
        s += "MAPCFG[%r] = dict(MAPCFG.get(%r, {}), **%r)\n" % (m, m, o)
    return s


def main():
    if sys.argv[1] == "--print":
        print(text(sys.argv[2]))
        return
    base, out = sys.argv[1], sys.argv[2]
    for arm in sys.argv[3:]:
        d = os.path.join(out, arm)
        if os.path.exists(d):
            shutil.rmtree(d)
        shutil.copytree(base, d)
        if arm.startswith("HOF"):
            ring = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "bots", "v15", "ring.py")
            shutil.copy(ring, os.path.join(d, "ring.py"))
        open(os.path.join(d, "mapcfg.py"), "a").write(text(arm))
        print(arm, ARMS[arm])


if __name__ == "__main__":
    main()
