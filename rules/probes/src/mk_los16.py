"""Write the picture of rules/probes/maps/los16x12.map26 (16x12, mirror-x) as PNG + ASCII for the official map editor.
Used by P34-P37 (bots/_probe/los_scale_vision.py): line of fire past walls, cost scale after an enemy kill, core vision.

Layout (team A side; team B is the x -> 15-x mirror):
  core A footprint (1..2, 1..2), anchor (1,1); voltium ore (3,1), (3,2) next to the core (harvesters feed it directly);
  walls (3,6) on the sentinel line y=6 from (1,6), (2,11) and (3,11) (two in a row, the first next to the turret) on
  the sentinel line y=11 from (1,11), and (3,10) on the gunner line y=10 from (1,10).
Usage (OUT_DIR is a scratch folder):
  python3 -I -B rules/probes/src/mk_los16.py OUT_DIR
  (cd .venv/lib/python3.13/site-packages/fcode/data/visualiser && python3 -m http.server 8765 --bind 127.0.0.1 &)
  (cd OUT_DIR && NODE_PATH=/opt/node-tools/node_modules node <repo>/tools/mapgen/conv.js los16x12)
then copy OUT_DIR/los16x12.map26 to rules/probes/maps/ (the official editor writes the .map26, as for maps/dev/)."""
import os
import sys

sys.dont_write_bytecode = True
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "mapgen"))
from mkpng_lib import png  # noqa: E402  (read-only import)

W, H = 16, 12
HALF = [(1, 1, "A"), (2, 1, "A"), (1, 2, "A"), (2, 2, "A"), (3, 1, "V"), (3, 2, "V"), (3, 6, "#"), (3, 10, "#"),
        (2, 11, "#"), (3, 11, "#")]


def rows():
    g = [["."] * W for _ in range(H)]
    for x, y, c in HALF:
        g[y][x] = c
        g[y][W - 1 - x] = {"A": "B"}.get(c, c)
    return ["".join(r) for r in g]


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    r = rows()
    png(r, os.path.join(out, "los16x12.png"))
    with open(os.path.join(out, "los16x12.txt"), "w") as f:
        f.write("\n".join(r) + "\n")
    print("\n".join(r))
