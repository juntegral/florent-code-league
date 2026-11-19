"""ASCII view of one allowed development pool map (refuses the sealed scoring maps)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "mapgen"))
import mapcodec  # noqa: E402
SEALED = {"sognefjord", "aland", "andoya", "gotland", "varanger"}
n = sys.argv[1]
assert n not in SEALED
m = mapcodec.read(os.path.join(HERE, "..", "..", "maps", n + ".map26"))
cores = {(x + dx, y + dy): "AB"[t] for (t, x, y) in m["cores"] for dx in (0, 1) for dy in (0, 1)}
for y, row in enumerate(m["rows"]):
    print("%2d " % y + "".join(cores.get((x, y), mapcodec.CHAR[t]) for x, t in enumerate(row)))
