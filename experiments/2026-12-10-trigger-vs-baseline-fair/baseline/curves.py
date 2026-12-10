"""Per-game curves from decode.py JSON: python3 -I out/curves.py out/dec/X.json US [r1,r2,...]
Prints per checkpoint round, for us and them: Ti stock, Ti collected, rate since previous checkpoint, harvesters,
conveyors, builders, turrets by kind, core hp."""
import json
import sys

d = json.load(open(sys.argv[1]))
us = sys.argv[2]
them = "B" if us == "A" else "A"
rs = [int(x) for x in sys.argv[3].split(",")] if len(sys.argv) > 3 else [10, 20, 30, 50, 75, 100, 150, 200, 300, 400, 500, 600, 700, 800, 900, 999]
R = d["rounds"]
rs = [r for r in rs if r < len(R)]
print("map %dx%d cores %s pit %s" % (d["header"]["width"], d["header"]["height"], d["header"]["cores"], d["header"]["pit"]))
prev = {us: (0, 0), them: (0, 0)}
for r in rs:
    row = R[r]
    out = []
    for side, t in (("us", us), ("them", them)):
        x = row[t]
        k = x["kinds"]
        pr, pc = prev[t]
        rate = (x["titanium_collected"] - pc) / float(r - pr) if r > pr else 0
        prev[t] = (r, x["titanium_collected"])
        tur = ",".join("%s%d" % (n[:3], k[n]) for n in ("spike", "sentinel", "gunner", "launcher", "barrier", "mine") if k.get(n))
        out.append("%s ti=%5d col=%6d rate=%5.1f H=%2d C=%3d S=%d B=%d [%s] hp=%d" % (
            side, x["titanium"], x["titanium_collected"], rate, k.get("harvester", 0), k.get("conveyor", 0),
            k.get("splitter", 0), k.get("builder_bot", 0), tur, x["core_hp"]))
    print("r%4d | %s | %s" % (r, out[0], out[1]))
