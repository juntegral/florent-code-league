"""Probe map cs20x10: 20x10, mirror-x, cores anchored (1,1)/(17,1), titanium ore at (4,1) and mirror (15,1).
The ore at (4,1) is NOT adjacent to the west core, so a harvester there can only output into adjacent conveyors."""
import sys
sys.path.insert(0, "/home/user/florent-code-league/tools/mapgen")
import mapcodec as mc
W, H = 20, 10
rows = [[mc.EMPTY] * W for _ in range(H)]
rows[1][4] = mc.TI
rows[1][W - 1 - 4] = mc.TI
m = {"width": W, "height": H, "rows": rows, "cores": [(0, 1, 1), (1, 17, 1)], "symmetry": 1, "game_mode": 0, "pit": None}
out = sys.argv[1]
mc.write(out, m)
d = mc.read(out)
print(d["width"], d["height"], d["cores"], d["symmetry"])
for r in d["rows"]:
    print("".join(mc.CHAR[t] for t in r))
