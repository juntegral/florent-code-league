"""Print a map as ASCII (. floor, # wall, ~ pit, t Ti ore, a Ax ore) with its core tiles (C).
  python3 -I experiments/2026-12-01-v103-siege-rollout/showmap.py MAP ..."""
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "tools", "mapgen"))
import mapcodec  # noqa: E402
from mapid_build import board  # noqa: E402

CH = {0: ".", 1: "#", 2: "t", 3: "?", 4: "a", 5: "~"}
for m in sys.argv[1:]:
    w, h, rows, extra = board(mapcodec.read(os.path.join(ROOT, "maps", m + ".map26")))
    print(m, w, h, str(extra)[:300])
    print("   " + "".join(str(x % 10) for x in range(w)))
    for y in range(h):
        print("%2d " % y + "".join(CH.get(rows[y][x], str(rows[y][x])) for x in range(w)))
