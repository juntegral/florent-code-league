"""Build the probe map: 16x8, mirror-x, cores top-left anchored at (1,1)/(13,1), voltium ore at (3,1)/(12,1)."""
import sys
sys.path.insert(0, "/home/user/florent-code-league/tools/mapgen")
import mapcodec as mc
W, H = 16, 8
rows = [[mc.EMPTY] * W for _ in range(H)]
rows[1][3] = mc.VOLT
rows[1][12] = mc.VOLT
m = {"width": W, "height": H, "rows": rows, "cores": [(0, 1, 1), (1, 13, 1)], "symmetry": 1, "game_mode": 0, "pit": None}
out = sys.argv[1]
mc.write(out, m)
d = mc.read(out)
print(d["width"], d["height"], d["cores"], d["symmetry"])
for r in d["rows"]:
    print("".join(mc.CHAR[t] for t in r))
