"""Print a map's engine grid (mapfeat.load): . empty  # wall  T Ti ore  V Voltium ore  (space) void  C core.
  python3 -I showmap.py MAP [Y0 Y1]"""
import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-29-map-plans"))
import mapfeat as mf  # noqa: E402
CH = {0: ".", 1: "#", 2: "T", 4: "V", 5: " "}
m, W, H, g = mf.load(sys.argv[1])
cores = set()
for c in m["cores"]:
    for dx in (0, 1):
        for dy in (0, 1):
            cores.add((c[1] + dx, c[2] + dy))
y0 = int(sys.argv[2]) if len(sys.argv) > 2 else 0
y1 = int(sys.argv[3]) if len(sys.argv) > 3 else H - 1
print("W H", W, H, "cores", m["cores"])
print("    " + "".join(str(x % 10) for x in range(W)))
for y in range(y0, y1 + 1):
    print("%3d " % y + "".join("C" if (x, y) in cores else CH.get(g.get((x, y)), "?") for x in range(W)))
