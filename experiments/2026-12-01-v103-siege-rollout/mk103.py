"""v103 arms: a copy of an upload folder (BASE) with MAPCFG overrides appended to its mapcfg.py (mk98.py's method).
  python3 -I mk103.py BASEDIR OUTROOT ARM ...        (OUTROOT/ARM is (re)made)
  python3 -I mk103.py --write ARM ...                (append the arms' overrides to bots/v15/mapcfg.py)
Seat entries of throw.raid: (core, L, Q, T, opts); L None = a walking raider (throwraid.py v103), opts: sched / siege / E.
Arms (each one map, one or both seats; the other seat entry left out = no raider there):
  HA / HB / H   hallands seat A / B / both: walking siege raiders from r8, every 30, cap 4
  HB2 / HB3     hallands B: raiders from r40 every 40, cap 3 / from r8 every 30, cap 2 (HB lost the mirror)
  HB4 / HB5     HB2 / HB with a raider spawned only when the stock leaves 150 above a builder (HB2 lost RUSHT)
  FA / FB / F   fano seat A / B / both: walking siege raiders from r8, every 30, cap 4
  AA            andoya seat A: the v67 throw raid with throw.siege and the early schedule (r12, every 30) on seat A only;
                seat B keeps the v67 raid as it is (andoya B v Clankers 5-1 on the server)
  HA5 FA5 FB5 AA5  HA / FA / FB / AA with keep 150 (HB5's form)
  GA / GB       gotland seat A / B walking siege raiders (gotland's winners raced instead: a control)"""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
SG = (3, True, 4)
WS = (8, 30, 4)           # walking: first raider r8, then every 30, at most 4


def walk(core, q, enemy, sch=WS, sg=SG, keep=None):
    o = {"E": enemy, "siege": sg, "sched": sch}
    if keep is not None:
        o["keep"] = keep
    return (core, None, q, (), o)


HAL_A = walk((1, 1), (3, 3), (28, 28))
HAL_B = walk((28, 28), (27, 27), (1, 1))
FAN_A = walk((3, 3), (5, 5), (11, 11))
FAN_B = walk((11, 11), (10, 10), (3, 3))
GOT_A = walk((2, 2), (4, 4), (32, 32))
GOT_B = walk((32, 32), (31, 31), (2, 2))
# andoya: v67's seat entries (mapcfg.py "andoya" throw.raid), seat A with the siege options added
AND_A = ((2, 5), (10, 10), (9, 10), ((14, 10), (13, 10), (14, 8), (13, 12), (14, 11), (13, 8), (14, 9), (15, 10)),
         {"siege": SG, "sched": (12, 30, 10)})
AND_B = ((20, 5), (13, 10), (14, 10), ((9, 10), (10, 10), (9, 8), (10, 12), (9, 11), (10, 8), (9, 9), (8, 10)))
ARMS = {
    "HA": ("hallands", {"throw.raid": (8, 30, 4, HAL_A)}),
    "HB": ("hallands", {"throw.raid": (8, 30, 4, HAL_B)}),
    "HB2": ("hallands", {"throw.raid": (40, 40, 3, walk((28, 28), (27, 27), (1, 1), (40, 40, 3)))}),
    "HB3": ("hallands", {"throw.raid": (8, 30, 2, walk((28, 28), (27, 27), (1, 1), (8, 30, 2)))}),
    "HB4": ("hallands", {"throw.raid": (40, 40, 3, walk((28, 28), (27, 27), (1, 1), (40, 40, 3), keep=150))}),
    "HB5": ("hallands", {"throw.raid": (8, 30, 4, walk((28, 28), (27, 27), (1, 1), keep=150))}),
    "H": ("hallands", {"throw.raid": (8, 30, 4, HAL_A, HAL_B)}),
    "FA": ("fano", {"throw.raid": (8, 30, 4, FAN_A)}),
    "FB": ("fano", {"throw.raid": (8, 30, 4, FAN_B)}),
    "F": ("fano", {"throw.raid": (8, 30, 4, FAN_A, FAN_B)}),
    "AA": ("andoya", {"throw.raid": (40, 40, 10, AND_A, AND_B)}),
    # keep-150 forms (HB5's fix for HB's mirror loss: a raider only when the stock leaves 150 above a builder)
    # HA5 keeps HB5's seat-B entry (HB5 is in bots/v15 since 2b81b4b; the throw.raid key holds both seats)
    "HA5": ("hallands", {"throw.raid": (8, 30, 4, walk((1, 1), (3, 3), (28, 28), keep=150),
                                        walk((28, 28), (27, 27), (1, 1), keep=150))}),
    # HA5 lost RUSHT 12/12 (core r204; base W r833) and CUTT 3/12: later first raiders on seat A, seat B = HB5
    "HA6": ("hallands", {"throw.raid": (60, 30, 4, walk((1, 1), (3, 3), (28, 28), (60, 30, 4), keep=150),
                                        walk((28, 28), (27, 27), (1, 1), keep=150))}),
    "HA7": ("hallands", {"throw.raid": (120, 30, 4, walk((1, 1), (3, 3), (28, 28), (120, 30, 4), keep=150),
                                        walk((28, 28), (27, 27), (1, 1), keep=150))}),
    "HA8": ("hallands", {"throw.raid": (200, 30, 4, walk((1, 1), (3, 3), (28, 28), (200, 30, 4), keep=300),
                                        walk((28, 28), (27, 27), (1, 1), keep=150))}),
    # HA6-8 spawned no raider at all (stock never left keep above a builder): same games as the base
    "HA9": ("hallands", {"throw.raid": (60, 30, 4, walk((1, 1), (3, 3), (28, 28), (60, 30, 4)),
                                        walk((28, 28), (27, 27), (1, 1), keep=150))}),
    "HA10": ("hallands", {"throw.raid": (30, 30, 4, walk((1, 1), (3, 3), (28, 28), (30, 30, 4), keep=150),
                                         walk((28, 28), (27, 27), (1, 1), keep=150))}),
    "HA11": ("hallands", {"throw.raid": (100, 30, 4, walk((1, 1), (3, 3), (28, 28), (100, 30, 4)),
                                         walk((28, 28), (27, 27), (1, 1), keep=150))}),
    "FA5": ("fano", {"throw.raid": (8, 30, 4, walk((3, 3), (5, 5), (11, 11), keep=150))}),
    "FB5": ("fano", {"throw.raid": (8, 30, 4, walk((11, 11), (10, 10), (3, 3), keep=150))}),
    "AA5": ("andoya", {"throw.raid": (40, 40, 10, AND_A[:4] + ({"siege": SG, "sched": (12, 30, 10), "keep": 150},), AND_B)}),
    "GA": ("gotland", {"throw.raid": (8, 30, 4, GOT_A)}),
    "GB": ("gotland", {"throw.raid": (8, 30, 4, GOT_B)}),
}


def line(arm):
    m, d = ARMS[arm]
    return "\n# v103 arm %s (experiments/2026-12-01-v103-siege-rollout/mk103.py)\nMAPCFG[%r] = dict(MAPCFG.get(%r, {}), **%r)\n" % (
        arm, m, m, d)


if __name__ == "__main__":
    if sys.argv[1] == "--write":
        p = os.path.join(ROOT, "bots", "v15", "mapcfg.py")
        for arm in sys.argv[2:]:
            s = open(p).read()
            assert "v103 arm %s " % arm not in s
            open(p, "a").write(line(arm))
            print("wrote", arm, ARMS[arm])
    else:
        base, out = sys.argv[1], sys.argv[2]
        arms = sys.argv[3:]
        name = "_".join(arms) if len(arms) > 1 else arms[0]
        dst = os.path.join(out, name)
        shutil.rmtree(dst, ignore_errors=True)
        shutil.copytree(base, dst)
        for arm in arms:
            open(os.path.join(dst, "mapcfg.py"), "a").write(line(arm))
        print(name, [ARMS[a] for a in arms])
