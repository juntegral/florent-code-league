"""Harvester place events per side per 100-round bucket, and how many re-use a tile that held our harvester (pulse)."""
import json, sys
d = json.load(open(sys.argv[1])); us = sys.argv[2]
seen = set(); b = {}; p = {}
for e in d["events"]:
    if e[1] == "place" and e[3] == us and e[4] == "harvester":
        k = e[0] // 100; t = (e[5], e[6])
        b[k] = b.get(k, 0) + 1
        if t in seen: p[k] = p.get(k, 0) + 1
        seen.add(t)
print("bucket: placed / re-placed on an old tile (pulse)")
for k in sorted(b): print("  r%d-%d: %d / %d" % (k * 100, k * 100 + 99, b[k], p.get(k, 0)))
