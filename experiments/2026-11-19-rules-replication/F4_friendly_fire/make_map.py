"""Probe map ff20x10: 20x10, mirror-x, cores anchored (1,1)/(17,1), voltium ore at (3,1)/(16,1) touching each core."""
import sys
sys.path.insert(0, "/home/user/florent-code-league/tools/mapgen")
import mapcodec as mc
W, H = 20, 10
rows = [[mc.EMPTY] * W for _ in range(H)]
rows[1][3] = mc.VOLT
rows[1][W - 1 - 3] = mc.VOLT
m = {"width": W, "height": H, "rows": rows, "cores": [(0, 1, 1), (1, 17, 1)], "symmetry": 1, "game_mode": 0, "pit": None}
out = sys.argv[1]
mc.write(out, m)
d = mc.read(out)
print(d["width"], d["height"], d["cores"], d["symmetry"])
for r in d["rows"]:
    print("".join(mc.CHAR[t] for t in r))
