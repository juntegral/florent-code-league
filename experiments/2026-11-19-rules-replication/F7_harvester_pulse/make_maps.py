"""Make the F7 probe maps (f7_adj12, f7_far12): 12x12, rot180, cores at (2,2)/(8,8) (top-left of 2x2), one titanium ore tile
orthogonally adjacent to each core: A ore (4,2) east of footprint (2..3,2..3); B ore (7,9) by symmetry."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools", "mapgen"))
import mapcodec as mc
W = H = 12
rows = [[mc.EMPTY] * W for _ in range(H)]
for (x, y) in [(4, 2)]:
    rows[y][x] = mc.TI
    rows[H - 1 - y][W - 1 - x] = mc.TI
m = {"width": W, "height": H, "rows": rows, "cores": [(0, 2, 2), (1, 8, 8)], "symmetry": 0, "game_mode": 0, "pit": None}
def save(name, m):
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "maps", name)
    mc.write(out, m)
    d = mc.read(out)
    print(out, d["cores"])
    for r in d["rows"]:
        print("".join(mc.CHAR[t] for t in r))
save("f7_adj12.map26", m)
# far map: ore (5,1) touches spawn tile (4,1) but not the core footprint (2..3,2..3); B ore (6,10) by symmetry
rows2 = [[mc.EMPTY] * W for _ in range(H)]
rows2[1][5] = mc.TI
rows2[H - 1 - 1][W - 1 - 5] = mc.TI
save("f7_far12.map26", dict(m, rows=rows2))
