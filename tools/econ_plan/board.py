"""The board of a .map26 file for the economy planner: terrain, cores, ore tiles, core inlets.

Terrain codes (tools/mapgen/mapcodec.py): 0 empty, 1 wall, 2 titanium ore, 4 voltium ore, 5 void.
A core sits on its 2x2 footprint (x..x+1, y..y+1) (R-CORE-01); its inlets are the 8 tiles orthogonally beside the
footprint (a conveyor there pointing into the core delivers, R-CNV-02); its spawn tiles are the 12 ring tiles (R-CORE-02).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "mapgen"))
import mapcodec as mc  # noqa: E402

EMPTY, WALL, TI, VOLT, VOID = mc.EMPTY, mc.WALL, mc.TI, mc.VOLT, mc.VOID
N4 = ((0, -1), (1, 0), (0, 1), (-1, 0))
DIRS = {"north": (0, -1), "east": (1, 0), "south": (0, 1), "west": (-1, 0)}
DIR_OF = {v: k for k, v in DIRS.items()}


class Board:
    def __init__(self, name):
        path = name if name.endswith(".map26") else os.path.join(ROOT, "maps", name + ".map26")
        self.name = os.path.basename(path)[:-6]
        m = mc.read(path)
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import mapid_build  # noqa: E402  (the engine's board: the pit's VOID columns / rows put in)
        self.w, self.h, rows, cores = mapid_build.board(m)
        self.g = [list(r) for r in rows]
        self.pit = m.get("pit")
        self.cores = [(x, y) for _t, x, y in sorted(cores)]   # seat A (team 0) first

    def inside(self, x, y):
        return 0 <= x < self.w and 0 <= y < self.h

    def terrain(self, x, y):
        return self.g[y][x]

    def open(self, x, y):
        """Not a wall or void (a builder may stand here when nothing blocks it)."""
        return self.inside(x, y) and self.g[y][x] not in (WALL, VOID)

    def foot(self, core):
        cx, cy = core
        return {(cx + i, cy + k) for i in (0, 1) for k in (0, 1)}

    def inlets(self, core):
        """(tile, direction into the core) for the open tiles orthogonally beside the footprint."""
        f = self.foot(core)
        out = []
        for (x, y) in sorted(f):
            for dx, dy in N4:
                t = (x + dx, y + dy)
                if t not in f and self.open(*t):
                    out.append((t, DIR_OF[(-dx, -dy)]))
        return out

    def ring(self, core):
        f = self.foot(core)
        cx, cy = core
        return [(x, y) for y in range(cy - 1, cy + 3) for x in range(cx - 1, cx + 3)
                if (x, y) not in f and self.open(x, y)]

    def ores(self, kind=TI):
        return [(x, y) for y in range(self.h) for x in range(self.w) if self.g[y][x] == kind]

    def half_of(self, core, t):
        """True when tile t is nearer this core than the other core (point-symmetric maps: our half)."""
        other = [c for c in self.cores if c != tuple(core)][0]
        a = (t[0] - core[0] - 0.5) ** 2 + (t[1] - core[1] - 0.5) ** 2
        b = (t[0] - other[0] - 0.5) ** 2 + (t[1] - other[1] - 0.5) ** 2
        return a < b

    def show(self, marks=None):
        ch = {EMPTY: ".", WALL: "#", TI: "T", VOLT: "V", VOID: " "}
        rows = []
        for y in range(self.h):
            rows.append("%2d " % y + "".join((marks or {}).get((x, y), ch[self.g[y][x]]) for x in range(self.w)))
        return "\n".join(rows)
