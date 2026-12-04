"""The raider (our builder spawned r0) per server replay: each of its heals / spike builds with our Ti stock at the end of
the round before, and the harvester price then (scaled the way the engine scales it is not in the replay: the stock is
printed so the zero-income hold, a harvester's price, can be read off). Counts of raider actions at stock < LOW.
  python3 -I raiderti.py LOW LAST REPLAY..."""
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode as D  # noqa: E402

low, last = int(sys.argv[1]), int(sys.argv[2])
for p in sys.argv[3:]:
    nm = os.path.basename(p)[:-4]
    us = nm.split("_")[-1]
    d = D.decode(p)
    ev, R = d["events"], d["rounds"]
    raider = next(e[2] for e in ev if e[1] == "place" and e[3] == us and e[4] == "builder_bot")
    death = next((e[0] for e in ev if e[1] == "remove" and e[2] == raider), None)
    c = Counter()
    for e in ev:
        if e[0] > last or e[2] != raider or e[0] < 12:
            continue
        if e[1] in ("heal", "build_action", "attack"):
            ti = R[e[0] - 1][us]["titanium"]
            c[e[1] + ("<%d" % low if ti < low else ">=%d" % low)] += 1
    print("%-16s raider died r%s | %s" % (nm, death, " ".join("%s:%d" % kv for kv in sorted(c.items()))))
