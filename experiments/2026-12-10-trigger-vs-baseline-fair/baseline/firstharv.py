"""First N harvesters of a team: round, tile, ore (T/V), death round, Chebyshev distance to own core and to enemy core.
python3 -I out/firstharv.py out/dec/X.json TEAM [N=8]"""
import json, sys
d = json.load(open(sys.argv[1])); t = sys.argv[2]; N = int(sys.argv[3]) if len(sys.argv) > 3 else 8
rows = d["header"]["rows"]
cores = {c["team"]: c["pos"] for c in d["header"]["cores"]}
def cc(x, y, c):
    dx = 0 if c[0] <= x <= c[0] + 1 else min(abs(x - c[0]), abs(x - c[0] - 1))
    dy = 0 if c[1] <= y <= c[1] + 1 else min(abs(y - c[1]), abs(y - c[1] - 1))
    return max(dx, dy)
o = "B" if t == "A" else "A"
H = sorted([e for e in d["lifetimes"] if e["team"] == t and e["kind"] == "harvester"], key=lambda e: e["born"])[:N]
for e in H:
    ch = rows[e["y"]][e["x"]] if isinstance(rows[e["y"]], str) else str(rows[e["y"]][e["x"]])
    print("r%3d (%2d,%2d) %s died %s  own-core %d enemy-core %d" % (e["born"], e["x"], e["y"], {"2": "Ti", "4": "Volt"}.get(ch, ch),
          e["died"], cc(e["x"], e["y"], cores[t]), cc(e["x"], e["y"], cores[o])))
