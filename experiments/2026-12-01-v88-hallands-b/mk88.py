"""v88 arms (hallands seat B only): a copy of an upload folder (BASE) with
  - MAPCFG["hallands"] overrides appended to its mapcfg.py (CFG), and/or
  - the seat-B opening replaced in race_sched_v78.py (OPEN): "o62" = the v62 opening (race_open_data.OPENS, the seat-B
    opening before v59), "clkN" = Clankers' seat-B order from server 6402d480_g1 (Clankers B 19,200 Ti beat our seat A;
    harvesters (25,21) r8, (25,17) r13, (21,21) r27, (21,25) r43), no mirror (same seat), to round N (sched_cap N).
  python3 -I mk88.py DATADIR BASEDIR OUTROOT ARM ...     (OUTROOT/ARM is (re)made)
  python3 -I mk88.py DATADIR --write ARM                 (append the arm to bots/v15/mapcfg.py / race_sched_v78.py)
DATADIR holds hallands_6402d480_g1_B_data.py (experiments/2026-11-30-v78-cells/ext78.py DATADIR hallands 6402d480_g1 B)."""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
B = (28, 28)
MINES_A = ((1, 1), ((9, 3), (6, 13), (6, 14), (4, 12), (5, 3)), {"n": 2, "from": 42})   # mapcfg.py v76, seat A unchanged

# seat B land.mines (mapcfg.py v76 htB146) with the enemy siege-sentinel tiles north of my core first: the sentinels that
# killed our core in the server TF games (6eb1edb4 (28,23) r225 / (29,24) r250; 0fc9e9ae (28,23) r93, (29,26) r106) and in
# the local S3 mirror (v75 seat A: (28,25) r222, (28,24) r228, (29,24) r249). An enemy cannot build on a mined tile.
SIEGE_B = ((28, 24), (28, 25), (29, 24), (28, 23), (29, 25), (29, 26))
MINES_BK = ((28, 28), SIEGE_B + ((20, 24), (26, 18), (26, 17), (24, 16), (20, 25)), {"n": 1, "from": 46})
ARMS = {
    "S2": ({"lam.starve": (2, (B,))}, None),
    "S3": ({"lam.starve": (3, (B,))}, None),
    "S4": ({"lam.starve": (4, (B,))}, None),
    "M0": ({"land.mines": (1000, MINES_A)}, None),
    "o62": ({}, "o62"),
    "c14": ({}, "clk14"),
    "c30": ({}, "clk30"),
    "c45": ({}, "clk45"),
    "c14S3": ({"lam.starve": (3, (B,))}, "clk14"),
    "c30S3": ({"lam.starve": (3, (B,))}, "clk30"),
    "o62S3": ({"lam.starve": (3, (B,))}, "o62"),
    "M0S3": ({"land.mines": (1000, MINES_A), "lam.starve": (3, (B,))}, None),
    "c30M0": ({"land.mines": (1000, MINES_A)}, "clk30"),
    "o62M0": ({"land.mines": (1000, MINES_A)}, "o62"),
    "K": ({"land.mines": (1000, MINES_A, MINES_BK)}, None),
    "S3K": ({"land.mines": (1000, MINES_A, MINES_BK), "lam.starve": (3, (B,))}, None),
}


def opening(datadir, op):
    sys.path.insert(0, os.path.join(ROOT, "bots", "v15"))
    if op == "o62":
        from race_open_data import OPENS
        s = dict(OPENS["hallands"][B])
        s["src"] = s["src"] + " v62 opening (v88 o62)"
        return s
    cap = int(op[3:])
    d = {}
    exec(open(os.path.join(datadir, "hallands_6402d480_g1_B_data.py")).read(), d)
    s = dict(d["SCHEDS"]["hallands"][B])
    s["ops"] = {b: [a for a in o if a[1] <= cap] for b, o in s["ops"].items()}
    s["ops"] = {b: o for b, o in s["ops"].items() if o}
    s["src"] = s["src"] + " Clankers seat B (v88 %s)" % op
    s["race"] = {"sched_cap": cap}
    return s


def texts(datadir, arm):
    cfg, op = ARMS[arm]
    mc = rs = ""
    if cfg:
        mc = ("\n# v88 arm %s (experiments/2026-12-01-v88-hallands-b/mk88.py)\nMAPCFG[\"hallands\"] = dict(MAPCFG[\"hallands\"], **%r)\n"
              % (arm, cfg))
    if op:
        rs = ("\n# v88 arm %s (experiments/2026-12-01-v88-hallands-b/mk88.py): hallands seat B opening %s\n"
              "SCHEDS_V78['hallands'] = dict(SCHEDS_V78['hallands'], **{})\nSCHEDS_V78['hallands'][%r] = %r\n"
              % (arm, op, B, opening(datadir, op)))
    return mc, rs


def main():
    datadir = sys.argv[1]
    if sys.argv[2] == "--write":
        mc, rs = texts(datadir, sys.argv[3])
        for fn, t in (("mapcfg.py", mc), ("race_sched_v78.py", rs)):
            if t:
                p = os.path.join(ROOT, "bots", "v15", fn)
                assert "v88 arm" not in open(p).read()
                open(p, "a").write(t)
        print("wrote", sys.argv[3])
        return
    base, out = sys.argv[2], sys.argv[3]
    for arm in sys.argv[4:]:
        dst = os.path.join(out, arm)
        shutil.rmtree(dst, ignore_errors=True)
        shutil.copytree(base, dst)
        mc, rs = texts(datadir, arm)
        if mc:
            open(os.path.join(dst, "mapcfg.py"), "a").write(mc)
        if rs:
            open(os.path.join(dst, "race_sched_v78.py"), "a").write(rs)
        print(arm, ARMS[arm][0], ARMS[arm][1])


main()
