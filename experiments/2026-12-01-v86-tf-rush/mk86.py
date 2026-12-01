"""v86 arms: copy the V75 upload folder and append a MAPCFG override for samso / fano seat A (TF's walking sentinel
builders; docs/build-v86-tf-rush-2026-12-01.md).
  python3 -I experiments/2026-12-01-v86-tf-rush/mk86.py UPDIR/v75 UPDIR ARM...     (makes UPDIR/<arm>)
  python3 -I experiments/2026-12-01-v86-tf-rush/mk86.py --write ARM                 (appends the arm to bots/v15/mapcfg.py)"""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))

# samso seat A (core (3,5)), V75's list: (8,11) (9,4) (10,4) (11,4) (7,6) (5,8) (6,5) (8,1) (7,1) (9,1) (8,0), builder 3.
SAMSO_A_V75 = "(8, 11), (9, 4), (10, 4), (11, 4), (7, 6), (5, 8), (6, 5), (8, 1), (7, 1), (9, 1), (8, 0)"
SAMSO_B_V75 = ("((21, 19), ((17, 17), (18, 13), (18, 14), (18, 21), (18, 20), (19, 20), (24, 18), (20, 17), (22, 15)),"
               " {\"n\": 2})")
FANO_B_V75 = "((11, 11), ((8, 8), (11, 4), (12, 5), (13, 10), (14, 8), (8, 12), (11, 14), (14, 14)))"


def samso(head, n=3):
    return ('MAPCFG["samso"] = dict(MAPCFG["samso"], **{"land.mines": (1000, ((3, 5), (%s, %s), {"n": %d}), %s)})\n'
            % (head, SAMSO_A_V75, n, SAMSO_B_V75))


def fano(tiles, n, frm=0, trig=None):
    o = '{"n": %d%s%s}' % (n, (', "from": %d' % frm) if frm else "", (', "trig": %r' % (trig,)) if trig else "")
    return ('MAPCFG["fano"] = dict(MAPCFG["fano"], **{"land.mines": (400, %s, ((3, 3), (%s), %s))})\n'
            % (FANO_B_V75, tiles, o))


# TF's first walker (thrown to (9,10) r8) passes (4,12) (4,11) (4,10) (4,9) (4,8) at r16-22 (new and old TF) on samso;
# on fano it passes (6,11) (5,11) (4,11) r16-18 then (3,10) (3,9) .. (2,5) r21-31; the r108 walker (10,1)..(6,1) r133-138.
FT = "(4, 11), (5, 11), (6, 11), (3, 10), (3, 9), (7, 1), (6, 1), (9, 1), (5, 1)"
ARMS = {
    "S1": samso("(4, 10), (4, 11), (4, 9)"),
    "S2": samso("(4, 10), (4, 9), (4, 11), (4, 12), (4, 8)"),
    "F1": fano(FT, 1),
    "F2": fano(FT, 2),
    "F3": fano(FT, 3),
}
FS = "(4, 11), (5, 11), (7, 1), (6, 1)"
ARMS.update({"F0": fano(FT, 0), "F2s": fano(FS, 2), "F3s": fano(FS, 3), "F1s": fano(FS, 1)})
ARMS.update({"F2t": fano(FT, 2, trig=(20, 36)), "F3t": fano(FT, 3, trig=(20, 36))})
for _f in ("F0", "F3", "F2s", "F3s", "F1s", "F2t", "F3t"):
    ARMS["S1" + _f] = ARMS["S1"] + ARMS[_f]
ARMS["S1F1"] = ARMS["S1"] + ARMS["F1"]
ARMS["S1F2"] = ARMS["S1"] + ARMS["F2"]
ARMS["S1F3"] = ARMS["S1"] + ARMS["F3"]
ARMS["S2F1"] = ARMS["S2"] + ARMS["F1"]
ARMS["S2F2"] = ARMS["S2"] + ARMS["F2"]
ARMS["S2F3"] = ARMS["S2"] + ARMS["F3"]

HDR = "\n# v86 arm %s (experiments/2026-12-01-v86-tf-rush/mk86.py)\n"

if __name__ == "__main__":
    if sys.argv[1] == "--write":
        a = sys.argv[2]
        with open(os.path.join(ROOT, "bots", "v15", "mapcfg.py"), "a") as f:
            f.write(HDR % a + ARMS[a])
        sys.exit(0)
    base, up = sys.argv[1], sys.argv[2]
    for a in sys.argv[3:]:
        d = os.path.join(up, a)
        if os.path.isdir(d):
            shutil.rmtree(d)
        shutil.copytree(base, d, ignore=shutil.ignore_patterns("__pycache__"))
        with open(os.path.join(d, "mapcfg.py"), "a") as f:
            f.write(HDR % a + ARMS[a])
        print(a, "ok")
