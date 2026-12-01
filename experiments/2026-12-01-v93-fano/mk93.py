"""v93 fano arms: a copy of an upload folder (BASE, mkup.py of bots/v15) with MAPCFG overrides appended to its mapcfg.py.
  python3 -I mk93.py BASEDIR OUTROOT ARM ...     (OUTROOT/ARM is (re)made)
  python3 -I mk93.py --write ARM                 (append the arm to bots/v15/mapcfg.py)
fano: seat A core (3,3), seat B core (11,11). Clankers' first builder walks the same path in every server game v61-v69
(summ93.py / the lifetimes paths): seat A (8,7)r5 (8,5)r7 (7,6)r10 (6,6)r11 (5,6)r12 (4,6)r13 (4,5)r15-20 and builds 5 of
its first 6 spikes on my side ((7,5)r8 (3,6)r14 (6,5)r17 (1,5)r23 (6,4)r28; (1,5) cuts my only titanium line);
seat B (8,6)r10 (9,6)r11 (9,7)r12 (10,7)r13-16, spike (11,7)r14 beside my first line. A mine kills a builder that steps on
it (40 = a builder's HP, R-MIN-06) and is hidden. The arms lay mines on those path tiles first (choke.mines picks the
nearest listed tile, so the two path tiles beside my core go before the v64 TF tiles)."""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
A_TF = ((9, 4), (8, 4), (9, 3), (10, 4))          # v64 choke.mines seat A (TF's sentinel tile and its neighbours)
A_CLK = ((5, 6), (6, 6))
B_CLK = ((10, 7), (9, 7))
ICPT = (50, 10, 3, 6)
A_RING = ((5, 5, "s"), (2, 5, "s"), (5, 2, "s"), (2, 2, "s"))      # spikes on the core's four diagonal corners (WER)
B_RING = ((10, 10, "s"), (13, 10, "s"), (10, 13, "s"), (13, 13, "s"))
ARMS = {
    # mines on Clankers' first walker's path, both seats; builder 0 (seat B: choke first, then the v70 land list)
    "M": {"fano": {"choke.mines": (200, ((3, 3), A_CLK + A_TF), ((11, 11), B_CLK)), "choke.n": 0}},
    # seat A only
    "MA": {"fano": {"choke.mines": (200, ((3, 3), A_CLK + A_TF)), "choke.n": 0}},
    # M + intercept (spike beside a lingering enemy builder near my core), both seats
    "MI": {"fano": {"choke.mines": (200, ((3, 3), A_CLK + A_TF), ((11, 11), B_CLK)), "choke.n": 0,
                    "land.intercept": ICPT}},
    "I": {"fano": {"land.intercept": ICPT}},
    # M with the listed order (choke.order, v93): the path tiles first, then the TF tiles
    # seat B only (seat A keeps the v64 list): the two path tiles
    "MB": {"fano": {"choke.mines": (200, ((3, 3), A_TF), ((11, 11), B_CLK)), "choke.n": 0}},
    # seat B only: we-eat-rocks corner ring (docs/pantheon-center-2026-12-01.md R1) then the path tiles, listed order
    "MBR": {"fano": {"choke.mines": (200, ((3, 3), A_TF), ((11, 11), B_RING + B_CLK)), "choke.n": 0, "choke.order": True}},
    # seat A: corner ring + Clankers path mines, then the v64 TF tiles, listed order (seat B as MBR)
    "MOR": {"fano": {"choke.mines": (200, ((3, 3), A_RING + A_CLK + A_TF), ((11, 11), B_RING + B_CLK)), "choke.n": 0,
                     "choke.order": True}},
    "MO": {"fano": {"choke.mines": (200, ((3, 3), A_CLK + A_TF), ((11, 11), B_CLK)), "choke.n": 0, "choke.order": True}},
}


def text(arm):
    s = "\n# v93 arm %s (experiments/2026-12-01-v93-fano/mk93.py)\n" % arm
    for m, o in ARMS[arm].items():
        s += "MAPCFG[%r] = dict(MAPCFG.get(%r, {}), **%r)\n" % (m, m, o)
    return s


def main():
    if sys.argv[1] == "--write":
        p = os.path.join(ROOT, "bots", "v15", "mapcfg.py")
        open(p, "a").write(text(sys.argv[2]))
        print("appended", sys.argv[2], "to", p)
        return
    base, out = sys.argv[1], sys.argv[2]
    for arm in sys.argv[3:]:
        d = os.path.join(out, arm)
        if os.path.exists(d):
            shutil.rmtree(d)
        shutil.copytree(base, d)
        open(os.path.join(d, "mapcfg.py"), "a").write(text(arm))
        print(arm, ARMS[arm])


main()
