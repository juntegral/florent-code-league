"""Our harvesters over a server replay: each harvester placed (round, tile) and removed (round, cause: enemy spike fire
within 1 / enemy builder attack on it / other), plus per 50-round window our builds by kind, heals, attacks, the Ti stock
range and the Ti collected in the window.  python3 -I harv.py REPLAY [LAST_ROUND]"""
import os, sys
from collections import Counter
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode as D
p = sys.argv[1]; last = int(sys.argv[2]) if len(sys.argv) > 2 else 400
us = os.path.basename(p)[:-4].split("_")[-1]; th = "B" if us == "A" else "A"
d = D.decode(p); ev = d["events"]; R = d["rounds"]
byr = {}
for e in ev: byr.setdefault(e[0], []).append(e)
print("==", os.path.basename(p), d["result"]["winner"] == us and "W" or "L", d["result"]["win_condition"], d["result"]["turns"])
for e in ev:
    if e[0] > last: break
    if e[1] in ("place", "remove") and e[3] == us and e[4] == "harvester":
        x, y = e[5], e[6]; cause = ""
        if e[1] == "remove":
            near = byr.get(e[0], []) + byr.get(e[0] - 1, [])
            if any(f[1] == "fire" and f[2] == th and f[3] == "spike" and max(abs(f[4] - x), abs(f[5] - y)) <= 1 for f in near if len(f) > 5):
                cause = "spike"
            elif any(f[1] == "attack" and f[3] == th and (f[6], f[7]) == (x, y) for f in near if len(f) > 7):
                cause = "bot"
            else:
                cause = "?"
        print("  r%-4d %-6s harv (%d,%d) %s" % (e[0], e[1], x, y, cause))
for lo in range(0, min(last, len(R) - 1), 50):
    hi = min(lo + 50, len(R) - 1)
    c = Counter()
    for r in range(lo, hi):
        for e in byr.get(r, ()):
            if e[1] == "place" and e[3] == us and r > 0 and e[4] != "builder_bot": c[e[4][:4]] += 1
            elif e[1] in ("heal", "attack") and e[3] == us: c[e[1]] += 1
            elif e[1] == "remove" and e[3] == us: c["x" + e[4][:4]] += 1
    ti = [R[r][us]["titanium"] for r in range(lo, hi)]
    k = R[hi][us]["kinds"]
    print("  r%3d-%3d col+%4d ti %3d..%3d | hv%d cv%d | %s" % (lo, hi, R[hi][us]["titanium_collected"] - R[lo][us]["titanium_collected"],
          min(ti), max(ti), k.get("harvester", 0), k.get("conveyor", 0), " ".join("%s%d" % kv for kv in sorted(c.items()))))
