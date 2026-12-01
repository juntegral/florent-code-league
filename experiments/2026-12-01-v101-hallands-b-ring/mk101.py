"""v101 arms: hallands seat B land.ring gated (docs/build-v101-hallands-b-ring-2026-12-01.md). A copy of an upload folder
(BASE = mkup.py of bots/v15) with one MAPCFG line appended to its mapcfg.py (as v94 mk94.py). Only seat B's core (28,28)
is listed, so seat A and every other map play the base.
  python3 -I mk101.py BASEDIR OUTROOT ARM ...     (OUTROOT/ARM is (re)made)
  python3 -I mk101.py --print ARM
Arms:
  R    = v94 ring as it was (r2 on, builder 0): spikes (27,27) (30,27) (27,30), mine (24,25)
  ARMS[...] below: gates / late / cheaper variants."""
import os
import shutil
import sys

CORE_B = (28, 28)
FULL = ((27, 27), (30, 27), (27, 30), (24, 25, "m"))
R_END = 1000

NOC = ((30, 27), (27, 30), (24, 25, "m"))      # without (27,27): the base's north-entrance line runs (26,27)-(27,27)-(28,27)
ARMS = {
    "R": (FULL, {}),
    "G50": (FULL, {"gate": 50}),                 # v94 gate: an enemy builder seen by the ring builder within r2 50 of my core
    "N": (NOC, {}),
    "G50N": (NOC, {"gate": 50}),
    # "orth" (ring.py v101): build / stand only orthogonally (the engine rule); without it the builder thrashes
    "RO": (FULL, {"orth": True}),
    "NO": (NOC, {"orth": True}),
    "G50O": (FULL, {"gate": 50, "orth": True}),
    "R1": (((27, 27),), {}),                     # the r16 corner spike alone (the only ring build before r89 in v94's wins)
    "G50NO": (NOC, {"gate": 50, "orth": True}),
    "NOK": (NOC, {"orth": True, "keep": 120}),   # cheaper: each build leaves the stock >= 120
    "N2O": (((30, 27), (27, 30)), {"orth": True}),  # the two spikes, no mine
    # gate_tur (ring.py v101): an enemy turret within Chebyshev 3 of my core block, or a sentinel / gunner within 4, by r150
    "T": (FULL, {"orth": True, "gate_tur": (3, 4), "gate_by": 150}),
    "TN": (NOC, {"orth": True, "gate_tur": (3, 4), "gate_by": 150}),
    "TK": (FULL, {"orth": True, "gate_tur": (3, 4), "gate_by": 150, "keep": 100}),   # T, each build leaves >= 100 Ti
    "R1O": (((27, 27),), {"orth": True}),
    "ROK": (FULL, {"orth": True, "keep": 200}),
    "MO": (((27, 27, "m"), (30, 27, "m"), (27, 30, "m"), (24, 25, "m")), {"orth": True}),   # cheap: mines only (6 Ti base)
}


def arm_cfg(arm):
    tiles, opt = ARMS[arm]
    e = (CORE_B, tiles, dict(opt)) if opt else (CORE_B, tiles)
    return {"hallands": {"land.ring": (R_END, e)}}


def text(arm):
    s = "\n# v101 arm %s (experiments/2026-12-01-v101-hallands-b-ring/mk101.py)\n" % arm
    for m, o in arm_cfg(arm).items():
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
        open(os.path.join(d, "mapcfg.py"), "a").write(text(arm))
        print(arm, arm_cfg(arm))


if __name__ == "__main__":
    main()
