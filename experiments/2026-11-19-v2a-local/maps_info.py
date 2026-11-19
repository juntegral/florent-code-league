"""Print size, cores, pit and ore counts of the ten development pool maps (sealed scoring maps are never opened)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "mapgen"))
import mapcodec  # noqa: E402
DEV = ["senja", "oresund", "fano", "dovre", "hallands", "tjorn", "heimaey", "lofoten", "samso", "inari"]
for n in DEV:
    m = mapcodec.read(os.path.join(HERE, "..", "..", "maps", n + ".map26"))
    tiles = [t for row in m["rows"] for t in row] if "rows" in m else []
    print(n, {k: v for k, v in m.items() if k != "rows"}, "Ti", tiles.count(2), "V", tiles.count(4), "walls", tiles.count(1))
