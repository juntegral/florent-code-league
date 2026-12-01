"""v102 arms (docs/build-v102-mine-cuts-2026-12-01.md): a copy of a base folder (bots/arch/mk.py's v75, built from this
branch's bots/v15 with the land.mines seat option "cap") with MAPCFG overrides appended to its mapcfg.py.
  python3 -I mk102.py BASEDIR OUTROOT ARM ...     (OUTROOT/ARM is (re)made)
  python3 -I mk102.py --print ARM                 (the override lines)
Evidence per tile: audit102.txt (server v55-71, our mines: laid / re-laid / kills / step% / ore). Rule: drop a listed tile
with <= 1 kill that is re-laid (laid >= 1.5 x games) or on our own routes / next to an ore; cap ("cap": 2 lays a game)
the other re-laid tiles under 5 % kills; keep (capx) tiles with >= 5 % kills or >= 3 kills in >= 3 games, the v86 / v88 /
v89 targeted tiles and gated lists."""
import os
import shutil
import sys

LM = "land.mines"
FANO_A = ((3, 3), ((4, 11), (5, 11), (6, 11), (3, 10), (3, 9), (7, 1), (6, 1), (9, 1), (5, 1)), {"n": 3, "trig": (20, 36)})
HAL_A = ((1, 1), ((9, 3), (6, 13), (6, 14), (4, 12), (5, 3)), {"n": 2, "from": 42})
HAL_B88 = ((28, 24), (28, 25), (29, 24), (28, 23), (29, 25), (29, 26))
HAL_B = ((28, 28), HAL_B88 + ((20, 24), (26, 18), (26, 17), (24, 16), (20, 25)), {"n": 1, "from": 46})
SAM_A = ((3, 5), ((8, 11), (9, 4), (10, 4), (11, 4), (7, 6), (5, 8), (6, 5), (8, 1), (7, 1), (9, 1), (8, 0)), {"n": 3})
SAM_B = ((21, 19), ((17, 17), (18, 13), (18, 14), (18, 21), (18, 20), (19, 20), (24, 18), (20, 17), (22, 15)), {"n": 2})


def drop(entry, tiles, **opt):
    o = dict(entry[2]) if len(entry) > 2 else {}
    o.update(opt)
    return (entry[0], tuple(t for t in entry[1] if (t[0], t[1]) not in tiles), o)


ARMS = {
    # fano seat B: (13,10) 608 laid / 64 games, 0 kills, on our route (step 100 %); (12,5) 84 / 1 kill, next to the centre
    # Ti (11,5); (8,12) 265 / 9 kills, (14,8) 168 / 3 kills capped at 2 lays; (8,8) 53 kills, (11,4) 6 kills (TF r18 walker)
    "FB1": {"fano": {LM: (400, ((11, 11), ((8, 8), (11, 4), (14, 8), (8, 12), (11, 14), (14, 14)),
                               {"cap": 2, "capx": ((8, 8), (11, 4))}), FANO_A)}},
    # FB2: FB1 and (11,4) out too (with (12,5) it held 2 of the 3 open tiles beside the centre Ti (11,5), v96 7)
    "FB2": {"fano": {LM: (400, ((11, 11), ((8, 8), (14, 8), (8, 12), (11, 14), (14, 14)),
                               {"cap": 2, "capx": ((8, 8),)}), FANO_A)}},
    # FB3 (drop only, no cap): the three tiles FB2 dropped, (13,10) (12,5) (11,4); the rest of the seat-B list as it is
    "FB3": {"fano": {LM: (400, ((11, 11), ((8, 8), (14, 8), (8, 12), (11, 14), (14, 14))), FANO_A)}},
    # hallands seat A: 1,274 mines on the 5 tiles, 4 kills (0.3 %); (4,12) 428 / 0, (6,13) 70 / 0 dropped, the rest capped
    "HA1": {"hallands": {LM: (1000, drop(HAL_A, {(4, 12), (6, 13)}, cap=2), HAL_B)}},
    # HA2: no seat-A list at all
    "HA2": {"hallands": {LM: (1000, HAL_B)}},
    # hallands seat B: (20,25) 712 / 68 games, 7 kills (3 games), next to an ore, our route: dropped; (24,16) 96 / 2 capped;
    # v88 tiles, (20,24) 18 kills, (26,17) 8, (26,18) 9 kept
    "HB1": {"hallands": {LM: (1000, HAL_A, drop(HAL_B, {(20, 25)}, cap=2,
                                                 capx=HAL_B88 + ((20, 24), (26, 17), (26, 18))))}},
    # samso seat A: (10,4) 136 / 0 kills next to an ore dropped; (9,4) 638 / 5, (6,5) 443 / 6 capped; the rest kept
    "SA1": {"samso": {LM: (1000, drop(SAM_A, {(10, 4)}, cap=2, capx=((8, 11), (11, 4), (7, 6), (5, 8), (8, 1), (7, 1),
                                                                       (9, 1), (8, 0))), SAM_B)}},
    # samso seat B: (18,20) 343 / 1, (18,21) 259 / 0, (17,17) 148 / 0 (ore) dropped; (20,17) 563 / 21, (22,15) 283 / 7,
    # (24,18) 227 / 10 capped; (19,20), (18,14), (18,13) kept
    "SB1": {"samso": {LM: (1000, SAM_A, drop(SAM_B, {(18, 20), (18, 21), (17, 17)}, cap=2,
                                              capx=((19, 20), (18, 14), (18, 13))))}},
    # heimaey seat A: the TF-walker tiles (kills r26-30 in the first lay) re-laid 74-162 times; capped at 2
    "HE1": {"heimaey": {LM: (1000, ((3, 5), ((10, 4), (9, 4), (10, 3), (8, 4), (8, 6), (8, 7)), {"n": 1, "cap": 2}))}},
    # lofoten seat B: (25,19) 141 / 52 games, 1 kill, capped at 2; the others (14-40 kills) kept
    "LB1": {"lofoten": {LM: (600, ((25, 25), ((22, 19), (19, 22), (25, 19), (19, 25), (19, 20), (22, 17), (17, 22)),
                                  {"cap": 2, "capx": ((22, 19), (19, 22), (19, 25), (19, 20), (22, 17), (17, 22))}))}},
    # aland choke.mines: (4,9) (4,10) (9,4) / (22,27) (21,27) (27,22) 0 kills in 42-58 games (my lines build over them)
    "AL1": {"aland": {"choke.mines": (150, ((3, 3), ((10, 4),)), ((27, 27), ((27, 21),)))}},
    # senja seat B choke.mines: (22,25) (22,24) 0 kills in 55 games, next to an ore
    "SN1": {"senja": {"choke.mines": (200, ((18, 21), ((21, 25), (23, 25))))}},
    # gotland: the TF order's mines on tiles with 0 kills in 48 (seat A) / 58 (seat B) server games are not laid; kept:
    # A (12,1) (12,2) (1,6), B (32,29) (32,28) (33,21) (23,33) (25,34)
    "GT1": {"gotland": {"race.skip_mines": ((1, 14), (10, 0), (0, 14), (2, 14), (1, 12), (12, 0), (10, 1), (0, 12), (2, 12),
                                            (10, 2), (3, 7), (3, 6), (2, 10), (2, 11), (3, 11), (1, 10),
                                            (34, 29), (23, 35), (23, 34), (34, 21), (35, 21), (35, 23), (33, 23), (34, 23),
                                            (25, 35), (25, 33), (33, 25), (33, 24), (32, 24), (34, 25))}},
}


def lines(arm):
    out = ["", "# v102 arm %s (experiments/2026-12-01-v102-mine-cuts/mk102.py)" % arm]
    for m, d in ARMS[arm].items():
        out.append("MAPCFG[%r] = dict(MAPCFG.get(%r, {}), **%r)" % (m, m, d))
    return "\n".join(out) + "\n"


def make(base, root, arm):
    dst = os.path.join(root, arm)
    if os.path.exists(dst):
        shutil.rmtree(dst)
    shutil.copytree(base, dst)
    parts = arm.split("+")
    with open(os.path.join(dst, "mapcfg.py"), "a") as f:
        for p in parts:
            f.write(lines(p))
    print(arm, dst)


if __name__ == "__main__":
    if sys.argv[1] == "--print":
        for a in sys.argv[2:]:
            print(lines(a))
    else:
        for a in sys.argv[3:]:
            make(sys.argv[1], sys.argv[2], a)
