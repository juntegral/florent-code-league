"""Print a map board and its symmetry (point / x-mirror / y-mirror mismatches).
  python3 -I experiments/2026-11-30-v78-cells/showmap.py MAP"""
import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, ROOT + "/tools/mapgen")
sys.path.insert(0, ROOT + "/tools")
import mapcodec  # noqa: E402
CH = mapcodec.CHAR
from mapid_build import board  # noqa: E402

w, h, rows, extra = board(mapcodec.read("/home/user/florent-code-league/maps/%s.map26" % sys.argv[1]))
print("%s %dx%d extra=%r" % (sys.argv[1], w, h, extra if not isinstance(extra, (list, dict)) or len(str(extra)) < 300 else "..."))
print("    " + "".join(str(x % 10) for x in range(w)))
for y in range(h):
    print("%3d " % y + "".join(CH.get(rows[y][x], "?") for x in range(w)))
for name, f in (("point", lambda x, y: (w - 1 - x, h - 1 - y)), ("xmir", lambda x, y: (w - 1 - x, y)),
                ("ymir", lambda x, y: (x, h - 1 - y))):
    print(name, sum(1 for y in range(h) for x in range(w) if rows[y][x] != rows[f(x, y)[1]][f(x, y)[0]]))
