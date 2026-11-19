"""Write rules/probes/maps/wide34.map26: 34x10, no pit, mirror-x, cores at (2,4) and (30,4).
Used by the `store` probe to show that the local engine runs a map wider than the documented 30 (R-MAP-01).
Run from the repo root: python3 -I -B rules/probes/src/mk_wide.py"""
import os
import sys

sys.dont_write_bytecode = True
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "mapgen"))
import mapcodec as mc  # noqa: E402  (read-only import)

W, H = 34, 10
rows = [[mc.EMPTY] * W for _ in range(H)]
m = {"width": W, "height": H, "rows": rows, "cores": [(0, 2, 4), (1, W - 2 - 2, 4)], "symmetry": 1, "game_mode": 0, "pit": None}
out = os.path.join(ROOT, "rules", "probes", "maps", "wide34.map26")
mc.write(out, m)
back = mc.read(out)
assert back["width"] == W and back["height"] == H and back["rows"] == rows
print("wrote", out, back["width"], back["height"], back["cores"])
