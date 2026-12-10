"""Own-churn count (found while reading alarms, not a trigger row): our buildings removed within 2 rounds of being
placed with no damage event on them in that span (we destroyed our own fresh building), per game and tile."""
import sys, os
from collections import Counter
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
from decode import decode
us = sys.argv[1]
for p in sys.argv[2:]:
    d = decode(p, with_entities=True)
    born = {}
    dmg = set()
    for e in d["events"]:
        if e[1] == "damage":
            dmg.add(e[2])
    c, rs = Counter(), {}
    for e in d["events"]:
        if e[1] == "place" and e[3] == us and e[4] != "builder_bot":
            born[e[2]] = e[0]
        if e[1] == "remove" and e[3] == us and e[2] in born and e[0] - born[e[2]] <= 2 and e[2] not in dmg:
            c[(e[4], e[5], e[6])] += 1
            rs.setdefault((e[4], e[5], e[6]), []).append(e[0])
    tot = sum(c.values())
    print(os.path.basename(p)[:8], os.path.basename(p)[-14:-9], "churn", tot, [(k, v, rs[k][0], rs[k][-1]) for k, v in c.most_common(4)])
