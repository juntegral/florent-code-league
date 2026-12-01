"""Print the 11x11 neighbourhood of each seat's core on the v94 maps (tile codes of mapid_build.board: 0 floor, 1/5 wall
or pit, others ore), with the ring tiles of mk94.py marked R / m.
  python3 -I experiments/2026-12-01-v94-ring/showcore.py"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "tools", "mapgen"))
sys.path.insert(0, HERE)
import mapcodec  # noqa: E402
from mapid_build import board  # noqa: E402
from mk94 import RING  # noqa: E402

MAPS = "/home/user/florent-code-league/maps"
for m, seats in RING.items():
    w, h, rows, _ = board(mapcodec.read(os.path.join(MAPS, m + ".map26")))
    for core, tiles, *_ in seats:
        mark = {(t[0], t[1]): ("m" if len(t) > 2 and t[2] == "m" else "R") for t in tiles}
        print("%s core %s  (w %d h %d)" % (m, core, w, h))
        for y in range(core[1] - 5, core[1] + 7):
            line = ""
            for x in range(core[0] - 5, core[0] + 7):
                if not (0 <= x < w and 0 <= y < h):
                    line += " "
                elif (x, y) in mark:
                    line += mark[(x, y)] if rows[y][x] == 0 else "!"
                elif core[0] <= x <= core[0] + 1 and core[1] <= y <= core[1] + 1:
                    line += "C"
                else:
                    line += {0: ".", 1: "#", 5: "~"}.get(rows[y][x], str(rows[y][x]))
            print("   " + line)
