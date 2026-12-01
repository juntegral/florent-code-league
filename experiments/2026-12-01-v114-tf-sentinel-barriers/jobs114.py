"""Write the v114 main job list (run114.py format) to stdout: paired base (v75 = bots/v15) vs arm per target cell.
Order (the machine is shared, load 15 on 4 cores: the most telling games first): RUSHT / CUTT / mirror seeds 1-6, the
non-target identity games, the TF puppets seeds 3-6 (puppet games barely change with the seed), then seeds 7-12.
  python3 -I jobs114.py [--round2] > jobs_main.txt"""
import sys
ROUND2 = "--round2" in sys.argv     # second round: the arms HBB2 / TJA2 (the base games are in the same result file)
CELLS = [("HBB2" if ROUND2 else "HBB", "hallands", "B", ["pup:tf78_hallands_B", "pup:tf77_hallands_B"]),
         ("TJA2" if ROUND2 else "TJA", "tjorn", "A", ["pup:tf78_tjorn_A", "pup:tf78b_tjorn_A"])]
TEST = ["rusht", "cutt", "mirror"]


def block(seeds, opps_of):
    for s in seeds:
        for arm, m, seat, pups in CELLS:
            for a in ("v75", arm):
                for o in opps_of(pups):
                    print(a, o, m, seat, s)


block(range(1, 7), lambda p: TEST)
# non-target cells: the arms must play the base's games there (seat keys only)
for a in (("v75", "HBB2", "TJA2") if ROUND2 else ("v75", "HBB", "TJA")):
    print(a, "rusht", "hallands", "A", 1)
    print(a, "rusht", "tjorn", "B", 1)
    print(a, "cutt", "samso", "A", 1)
block(range(3, 7), lambda p: p)
block(range(7, 13), lambda p: TEST)
block(range(7, 13), lambda p: p)
