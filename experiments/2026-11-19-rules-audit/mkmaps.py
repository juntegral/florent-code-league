"""Probe maps for docs/rules-audit.md. Uses the repo's map codec (read-only import)."""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, "/home/user/florent-code-league/tools/mapgen")
import mapcodec as mc
CH = {".": 0, "#": 1, "T": 2, "V": 4}
def rot(rows):
    """Fill the grid so that it is symmetric under 180-degree rotation (left-top features win)."""
    H, W = len(rows), len(rows[0])
    g = [list(r) for r in rows]
    for y in range(H):
        for x in range(W):
            if g[y][x] != ".":
                g[H - 1 - y][W - 1 - x] = g[y][x]
    return g
def mk(name, rows, coreA, mode=0, pit=None):
    g = rot(rows)
    H, W = len(g), len(g[0])
    cb = (W - 2 - coreA[0], H - 2 - coreA[1])
    m = {"width": W, "height": H, "rows": [[CH[c] for c in r] for r in g], "cores": [(0, coreA[0], coreA[1]), (1, cb[0], cb[1])],
         "symmetry": 0, "game_mode": mode, "pit": pit}
    mc.write("maps/%s.map26" % name, m)
    print(name, W, H, "coreA", coreA, "coreB", cb, "mode", mode, "pit", pit)
    for r in g:
        print("   " + "".join(r))
E0 = "." * 16
# m1: Ti ore orthogonally adjacent to core (4,4), diagonal (4,6), isolated (7,1)
m1 = [E0, ".......T........", E0, E0, "....T...........", E0, "....T...........", E0, E0, E0]
mk("m1", m1, (2, 4))
# m2: wall column x=7 rows 0..2, ore at (2,8)
m2 = [".......#........", ".......#........", ".......#........", E0, E0, E0, E0, E0, "..T.............", E0]
mk("m2", m2, (2, 4))
# m3: voltium ore at (5,4)
m3 = [E0, E0, E0, E0, ".....V..........", E0, E0, E0, E0, E0]
mk("m3", m3, (2, 4))
mk("m3eco", m3, (2, 4), mode=1)
mk("m3pit2", m3, (2, 4), pit={"axis": "x", "at": 8, "width": 2})
mk("m3pit3", m3, (2, 4), pit={"axis": "x", "at": 8, "width": 3})
mk("m3ecopit2", m3, (2, 4), mode=1, pit={"axis": "x", "at": 8, "width": 2})
mk("m3ecopit4", m3, (2, 4), mode=1, pit={"axis": "x", "at": 8, "width": 4})
