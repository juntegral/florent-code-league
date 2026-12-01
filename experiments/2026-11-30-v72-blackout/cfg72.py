"""v72 land.mines lists (mines only) on the ground cuts between the cores (cuts.py: every walk between the cores, 4- and
8-neighbour without squeezing between two walls, crosses them), per seat, in the order the land builder lays them.
Evidence for the cut tiles: blk.py (our server games v>=46 vs Clankers / Coreflood, entry tiles at Chebyshev <= 8).
  python3 -I cfg72.py NAME   -> the JSON override dict of arm NAME (for mkarm.py)"""
import json, sys

# senja: the wall band y 12-13 is open only at x 0, 22, 23, 25 (showmap senja). Server entries for seat B (core (18,21)):
# (22,13) 13, (25,13) 11, (23,13) 4 of 28; seat A (core (18,3)): (22,11) 5, (25,11) 4, (14,9) 5 (past the band).
SENJA_B = [(22, 13), (23, 13), (25, 13), (22, 12), (23, 12), (25, 12), (0, 13), (0, 12)]
SENJA_A = [(22, 12), (23, 12), (25, 12), (22, 13), (23, 13), (25, 13), (0, 12), (0, 13)]
# samso: the diagonal wall (16,3)..(9,22) leaves two 3-tile gaps, rows 0-2 above (15,3)/(16,3) and rows 23-25 below
# (9,22)/(10,22). Seat B (core (21,19)) entries: (18,11) 18 (from the top gap), (13,21) 4, (13,23) 4 (bottom gap); seat A
# (core (3,5)): (8,13) 9 (bottom gap), (11,5) 6, (11,4) 3, (11,2) 3 (top gap).
SAMSO_A = [(9, 23), (9, 24), (9, 25), (15, 0), (15, 1), (15, 2), (8, 23), (8, 24), (8, 25), (14, 0), (14, 1), (14, 2)]
SAMSO_B = [(16, 2), (16, 1), (16, 0), (10, 23), (10, 24), (10, 25), (17, 2), (17, 1), (17, 0), (11, 23), (11, 24),
           (11, 25)]
# gotland seat B (core (32,32)): the corridors of its triangle, row 22-23 at x 33-35 and column 22-23 at y 33-35, less
# the tiles of the race order's own conveyors there ((35,21..23), (21..25,33), (25,34), (25,35); race_sched_data B);
# server entries (34,24) 5, (33,24) 2.
GOT_B = [(33, 22), (34, 22), (22, 34), (22, 35), (33, 23), (34, 23), (23, 34), (23, 35), (34, 24), (33, 24)]


def lm(*seats):
    return [1000] + [[list(c), [list(t) for t in tiles]] + list(rest) for c, tiles, *rest in seats]


import os  # noqa: E402
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "bots", "v15"))
from mapcfg import MAPCFG  # noqa: E402  (gotland seat A's v71 seal is kept as it is)
GOT_A = MAPCFG["gotland"]["land.mines"][1]

ARMS = {
    "sj": {"senja": {"land.mines": lm(((18, 3), SENJA_A), ((18, 21), SENJA_B)), "land.n": 1}},
    "sj0": {"senja": {"land.mines": lm(((18, 3), SENJA_A), ((18, 21), SENJA_B)), "land.n": 0}},
    "ss": {"samso": {"land.mines": lm(((3, 5), SAMSO_A), ((21, 19), SAMSO_B)), "land.n": 1}},
    "ss0": {"samso": {"land.mines": lm(((3, 5), SAMSO_A), ((21, 19), SAMSO_B)), "land.n": 0}},
    "sjB2": {"senja": {"land.mines": lm(((18, 3), SENJA_A), ((18, 21), SENJA_B, {"n": 2})), "land.n": 1}},
    "sjB3": {"senja": {"land.mines": lm(((18, 3), SENJA_A), ((18, 21), SENJA_B, {"n": 3})), "land.n": 1}},
    "sjA": {"senja": {"land.mines": lm(((18, 3), SENJA_A)), "land.n": 1}},
    "ss2": {"samso": {"land.mines": lm(((3, 5), SAMSO_A), ((21, 19), SAMSO_B)), "land.n": 2}},
    "ss3": {"samso": {"land.mines": lm(((3, 5), SAMSO_A), ((21, 19), SAMSO_B)), "land.n": 3}},
    "gb1": {"gotland": {"land.mines": lm(tuple(GOT_A), ((32, 32), GOT_B, {"n": 1, "first": False}))}},
    "gb1f": {"gotland": {"land.mines": lm(tuple(GOT_A), ((32, 32), GOT_B, {"n": 1, "first": True}))}},
    "gb3f": {"gotland": {"land.mines": lm(tuple(GOT_A), ((32, 32), GOT_B, {"n": 3, "first": True}))}},
}

if __name__ == "__main__":
    print(json.dumps(ARMS[sys.argv[1]]))
