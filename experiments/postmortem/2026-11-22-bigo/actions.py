"""Whole-game counts of builder attacks and heals per team (decoded games from verify_maps.py; A = us, B = Big O) and
their titanium cost by the rules: an attack costs 2 Ti for 2 damage, a heal 1 Ti for +4 (docs/florent-docs.md:1711,
R-ATK-02, R-HEAL-01). Usage: python3 -I actions.py DECODED_DIR > actions.txt"""
import json
import os
import sys
d = sys.argv[1]
print("game  B_attacks(Ti)  A_heals(Ti)  A_attacks(Ti)  B_heals(Ti)")
for n in (1, 2, 4, 5, 6, 7):
    g = json.load(open(os.path.join(d, "game_%d.json" % n)))
    c = {}
    for e in g["events"]:
        if e[1] in ("attack", "heal"):
            c[(e[1], e[3])] = c.get((e[1], e[3]), 0) + 1
    ba, ah, aa, bh = c.get(("attack", "B"), 0), c.get(("heal", "A"), 0), c.get(("attack", "A"), 0), c.get(("heal", "B"), 0)
    print("%4d  %6d (%5d)  %5d (%5d)  %6d (%5d)  %5d (%5d)" % (n, ba, 2 * ba, ah, ah, aa, 2 * aa, bh, bh))
