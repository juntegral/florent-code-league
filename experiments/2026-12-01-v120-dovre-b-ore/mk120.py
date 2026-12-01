"""v120 arms: a copy of the base upload folder (mkup.py of bots/v15 -> v75) with one MAPCFG line appended for dovre seat B
(core (27,27)) (docs/build-v120-dovre-b-ore-2026-12-01.md).
  python3 -I mk120.py BASEDIR OUTROOT ARM
ARMS (all on the seat key "dovre@27,27"; seat A and other maps untouched):
  C1   choke.mines (19,21) by builder 3 (the middle tile of the row-21 corridor the Clankers raider crosses r37-67)
  C2   choke.mines (19,21) then (20,21), listed order (choke.order): a second mine for the second raider (r107-287)
  C3   C1 by builder 0
  C4   C1 with the seat option from 11 (choke.py v120): builder 3 first lays its own r10 mine (30,26), then the corridor
  C5   C1 with from 20
  C6   C1 with from 22 (builder 3 stands at (21,21) r23 in the server losses and the local base)
  C7   C1 with from 36 (after TF's r36 corridor walker; Clankers' raider crosses r37-67, 37 of 38 games r45+)
  C8   C7 + r_end 70 + near 6 (choke.py v120 "near": the tile is started only within Manhattan 6 of builder 3)
  C9   C7 + r_end 70 + near 8
  R0   no (24,29) land mine on seat B (the v89 line off: land.mines False on the seat key) - the pre-v69 layout
"""
import os
import shutil
import sys

K = "dovre@27,27"
ARMS = {
    "C1": {"choke.mines": (200, ((27, 27), ((19, 21),), {"n": 3}))},
    "C2": {"choke.mines": (200, ((27, 27), ((19, 21), (20, 21)), {"n": 3})), "choke.order": True},
    "C3": {"choke.mines": (200, ((27, 27), ((19, 21),), {"n": 0}))},
    "C4": {"choke.mines": (200, ((27, 27), ((19, 21),), {"n": 3, "from": 11}))},
    "C5": {"choke.mines": (200, ((27, 27), ((19, 21),), {"n": 3, "from": 20}))},
    "C6": {"choke.mines": (200, ((27, 27), ((19, 21),), {"n": 3, "from": 22}))},
    "C7": {"choke.mines": (200, ((27, 27), ((19, 21),), {"n": 3, "from": 36}))},
    "C8": {"choke.mines": (70, ((27, 27), ((19, 21),), {"n": 3, "from": 36, "near": 6}))},
    "C9": {"choke.mines": (70, ((27, 27), ((19, 21),), {"n": 3, "from": 36, "near": 8}))},
    "R0": {"land.mines": False},
}


def main():
    base, out, arm = sys.argv[1], sys.argv[2], sys.argv[3]
    d = os.path.join(out, arm)
    shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(base, d)
    s = "\n# v120 arm %s (experiments/2026-12-01-v120-dovre-b-ore/mk120.py)\n" % arm
    s += "MAPCFG[%r] = dict(MAPCFG.get(%r, {}), **%r)\n" % (K, K, ARMS[arm])
    open(os.path.join(d, "mapcfg.py"), "a").write(s)
    print(arm, d, ARMS[arm])


if __name__ == "__main__":
    main()
