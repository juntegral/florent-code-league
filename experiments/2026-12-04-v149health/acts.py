"""Losses: our builder actions by kind per round window (build:<kind> / heal / attack), our line pieces placed and
killed by an enemy spike per window, Ti stock mean, builders alive.  python3 -I acts.py REPLAY..."""
import os
import sys
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
from decode import decode  # noqa: E402

W = ((0, 100), (100, 200), (200, 400), (400, 1001))
for path in sys.argv[1:]:
    base = os.path.basename(path)[:-4]
    us = base[-1]
    th = "B" if us == "A" else "A"
    d = decode(path, with_entities=True)
    if d["result"]["winner"] == us:
        continue
    ev, R = d["events"], d["rounds"]
    byr = {}
    for e in ev:
        byr.setdefault(e[0], []).append(e)
    print("==", base)
    for lo, hi in W:
        if lo >= len(R):
            break
        c = Counter()
        for r in range(lo, min(hi, len(R))):
            for e in byr.get(r, ()):
                if e[1] == "place" and e[3] == us and e[4] != "builder_bot" and r > 0:
                    c["b:" + e[4]] += 1
                elif e[1] in ("heal", "attack") and e[3] == us:
                    c[e[1]] += 1
                elif e[1] == "remove" and e[3] == us and e[4] in ("conveyor", "harvester", "splitter"):
                    if any(f[1] == "fire" and f[2] == th and f[3] == "spike" and max(abs(f[4] - e[5]), abs(f[5] - e[6])) <= 1
                           for f in byr.get(r, ())):
                        c["lost_" + e[4][:4]] += 1
        rr = range(lo, min(hi, len(R)))
        ti = sum(R[r][us]["titanium"] for r in rr) // len(rr)
        bb = R[rr[-1]][us]["kinds"].get("builder_bot", 0)
        print("  r%d-%d Ti_mean %d builders %d | %s" % (lo, hi - 1, ti, bb, " ".join("%s %d" % kv for kv in sorted(c.items()))))
