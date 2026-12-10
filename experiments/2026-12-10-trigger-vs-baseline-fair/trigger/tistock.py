"""Our Ti stock vs the sentinel / spike price at that round (price = floor(base x scale), scale = 1 + sum of the
per-kind increments of our live entities, docs/florent-docs.md l.1334/1395), plus ammo and core HP.
  python3 -I out/tistock.py DECODED.json US R0 R1 STEP"""
import json, sys
INC = {"conveyor": .01, "splitter": .01, "barrier": .01, "mine": .01, "harvester": .05, "launcher": .10, "spike": .10,
       "builder_bot": .20, "gunner": .20, "sentinel": .20}
d = json.load(open(sys.argv[1])); us = sys.argv[2]; a, b, s = map(int, sys.argv[3:6])
for r in range(a, min(b, len(d["rounds"]) - 1) + 1, s):
    R = d["rounds"][r][us]; k = R["kinds"]
    sc = 1 + sum(INC.get(n, 0) * c for n, c in k.items())
    print("r%d Ti %d  sentinel %d spike %d  ammo %d core %d  harv %d bots %d" % (r, R["titanium"], int(30 * sc), int(20 * sc), R["ammo"], R["core_hp"], k.get("harvester", 0), k.get("builder_bot", 0)))
