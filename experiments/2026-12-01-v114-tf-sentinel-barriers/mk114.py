"""v114 arms: a copy of an upload folder (BASE) with MAPCFG lines appended to its mapcfg.py (mk103.py's method).
  python3 -I mk114.py BASEDIR OUTROOT ARM ...        (OUTROOT/ARM is (re)made)
  python3 -I mk114.py --show ARM                     (print the arm's lines)
Seat keys "<map>@<core x>,<core y>" (mapid.py, v103) hold one seat's keys, laid on that map's set for that seat only.
land.mines tile (x, y, "b") = a barrier kept on that tile (landmine.py v71), mark "DL land.mines mine at=x,y k=b".
Arms:
  NOHB5     hallands B without the HB5 walking siege (= server v78 on hallands B: the fidelity base for the tf78 puppet)
  HBB       hallands B: TF's sentinel tiles of the server losses as barriers, ahead of the v88 mine list
  NOHB5_HBB NOHB5 + HBB (the barriers without the siege raiders: the mechanism)
  (fano / tjorn arms are added below once their fidelity is known)"""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))

# hallands seat B (core (28,28)): v88's list (bots/v15/mapcfg.py, mines on TF's old north sentinel tiles, then the v76
# stand tiles), builder 1 from r46.
HB_V88 = [(28, 24), (28, 25), (29, 24), (28, 23), (29, 25), (29, 26), (20, 24), (26, 18), (26, 17), (24, 16), (20, 25)]
# TF's core-shooting sentinel tiles not yet in the v88 list (server v70-v78, run114 sentstats / spots.py):
#   v78 (24,24) r80, (23,28) r164, (23,29) r179, (27,30) r202 (ring), (30,28) r212 (ring)
#   v70-77 (24,24) r80, (26,25) r284, (28,26) r307, (29,23) r439
HB_BAR = [(24, 24, "b"), (23, 28, "b"), (23, 29, "b"), (26, 25, "b"), (28, 26, "b"), (29, 23, "b")]

ARMS = {
    "NOHB5": ["MAPCFG['hallands'] = {k: v for k, v in MAPCFG['hallands'].items() if k != 'throw.raid'}"],
    "HBB": ["MAPCFG['hallands@28,28'] = dict(MAPCFG.get('hallands@28,28', {}), **{'land.mines': (1000, (%r, %r, {'n': 1, 'from': 46}))})"
            % ((28, 28), tuple(HB_BAR + HB_V88))],
}
ARMS["NOHB5_HBB"] = ARMS["NOHB5"] + ARMS["HBB"]

# HBB lost the V75 mirror 7 of 12 (W->L 7; our Ti collected 3,670 -> 850 in s2): its first barriers (26,25) r46 and
# (28,26) r48 sit on my second line's way into the core's north entrance ((26,25)-(26,27)-(27,27)-(28,27), build v101 1).
# HBB2: only the far tiles off that way, after v88's six north mines (laid r50-59), before its stand-tile mines.
HB_BAR2 = [(24, 24, "b"), (23, 28, "b"), (23, 29, "b"), (29, 23, "b")]
ARMS["HBB2"] = ["MAPCFG['hallands@28,28'] = dict(MAPCFG.get('hallands@28,28', {}), **{'land.mines': (1000, (%r, %r, {'n': 1, 'from': 46}))})"
                % ((28, 28), tuple(HB_V88[:6] + HB_BAR2 + HB_V88[6:]))]

# tjorn (tiles114.py: TF's core-shooting sentinel tiles of the v70+ server losses minus spawn ring / ore / walk cuts).
# seat A (core (3,13)) has no land.mines entry today: builder 1 (land.n) lays the barriers in TF's build-round order
# ("order"), r_end 500. Seat B (core (17,13)): the v70 list (south-edge mines (14,17) (12,17) first, then TF's east-edge
# route), the barriers after the two south-edge mines.
TJ_A = [(7, 10, "b"), (0, 9, "b"), (4, 8, "b"), (3, 8, "b"), (3, 9, "b"), (3, 11, "b"), (1, 11, "b")]
TJ_B_V70 = [(14, 17), (12, 17), (21, 5), (21, 3), (21, 7), (20, 8), (19, 8), (21, 10), (21, 12), (19, 17)]
TJ_B = [(14, 10, "b"), (18, 8, "b"), (17, 10, "b"), (13, 10, "b"), (18, 9, "b")]
ARMS["TJA"] = ["MAPCFG['tjorn@3,13'] = dict(MAPCFG.get('tjorn@3,13', {}), **{'land.mines': (500, (%r, %r, {'order': True}))})"
               % ((3, 13), tuple(TJ_A))]
ARMS["TJB"] = ["MAPCFG['tjorn@17,13'] = dict(MAPCFG.get('tjorn@17,13', {}), **{'land.mines': (500, (%r, %r))})"
               % ((17, 13), tuple(TJ_B_V70[:2] + TJ_B + TJ_B_V70[2:]))]
# TJA laid its first barrier r88-r128 ((7,10) first: TF's r9 / r62 sentinel, out of reach in time) - after TF's (0,9)
# r101 / (4,8) r109 / (3,8) r116 in the server games. TJA2: (7,10) out, the tiles by shots on my core (3,8) 500,
# (3,9) 411, (4,8) 106, (1,11) 78, (0,9) 26, (3,11) 3.
TJ_A2 = [(3, 8, "b"), (3, 9, "b"), (4, 8, "b"), (1, 11, "b"), (0, 9, "b"), (3, 11, "b")]
ARMS["TJA2"] = ["MAPCFG['tjorn@3,13'] = dict(MAPCFG.get('tjorn@3,13', {}), **{'land.mines': (500, (%r, %r, {'order': True}))})"
                % ((3, 13), tuple(TJ_A2))]
# TJB lost the tf77_tjorn_B puppet (W r540-568 -> L r164: one barrier laid, the east-edge mines late): the barriers after
# the whole v70 list instead
ARMS["TJB2"] = ["MAPCFG['tjorn@17,13'] = dict(MAPCFG.get('tjorn@17,13', {}), **{'land.mines': (500, (%r, %r))})"
                % ((17, 13), tuple(TJ_B_V70 + TJ_B))]

ARMS["NOHB5_HBB2"] = ARMS["NOHB5"] + ARMS["HBB2"]   # HBB2 without the HB5 siege: the relocation-risk check


def lines(arm):
    return ["# v114 arm %s (experiments/2026-12-01-v114-tf-sentinel-barriers/mk114.py)" % arm] + ARMS[arm]


def main():
    if sys.argv[1] == "--show":
        for a in sys.argv[2:]:
            print("\n".join(lines(a)))
        return
    base, outroot = sys.argv[1], sys.argv[2]
    for arm in sys.argv[3:]:
        dst = os.path.join(outroot, arm)
        shutil.rmtree(dst, ignore_errors=True)
        shutil.copytree(base, dst)
        with open(os.path.join(dst, "mapcfg.py"), "a") as f:
            f.write("\n" + "\n".join(lines(arm)) + "\n")
        print(arm, dst)


if __name__ == "__main__":
    main()
