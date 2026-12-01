"""v89: how often our own buildings stood on candidate tiles by R1 in local replays (the seat given per file pattern), and
how often an enemy builder stepped on them (where a mine would block my lines / meet theirs).
  python3 -I use89.py R1 SEAT TILES REPLAY ...      TILES = "25,25 23,29 ..." """
import collections
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "replay"))
import decode  # noqa: E402

R1, SEAT = int(sys.argv[1]), sys.argv[2]
tiles = [tuple(int(v) for v in t.split(",")) for t in sys.argv[3].split()]
own = collections.Counter()
n = 0
for rep in sys.argv[4:]:
    try:
        d = decode.decode(rep, with_entities=True)
    except Exception:
        continue
    n += 1
    s = set()
    for e in d["lifetimes"]:
        if e["team"] == SEAT and e["born"] <= R1 and e["kind"] not in ("builder_bot", "core", "mine") and (e["x"], e["y"]) in tiles:
            s.add((e["x"], e["y"]))
    for t in s:
        own[t] += 1
print("%d replays, seat %s, our buildings (not mines) by r%d: %s" % (n, SEAT, R1, " ".join("%d,%d:%d" % (t[0], t[1], own[t]) for t in tiles)))
