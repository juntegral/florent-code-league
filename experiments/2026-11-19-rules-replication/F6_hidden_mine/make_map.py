"""Probe map mine12x8: 12x8 open board, mirror-x, cores anchored (1,3) team A / (9,3) team B. No ore, no walls."""
import sys
sys.path.insert(0, "/home/user/florent-code-league/tools/mapgen")
import mapcodec as mc
W, H = 12, 8
rows = [[mc.EMPTY] * W for _ in range(H)]
m = {"width": W, "height": H, "rows": rows, "cores": [(0, 1, 3), (1, 9, 3)], "symmetry": 1, "game_mode": 0, "pit": None}
out = sys.argv[1]
mc.write(out, m)
d = mc.read(out)
print(d["width"], d["height"], d["cores"], d["symmetry"])
for r in d["rows"]:
    print("".join(mc.CHAR[t] for t in r))
