"""v61 choke build: where one seat's titanium goes (a local game).  Per window of W rounds: titanium stock at its end,
titanium collected in it, and the buildings / bots that seat placed in it by kind (decode.py events "place"), plus the
seat's buildings / units lost by kind.  Usage: python3 -I spend.py REPLAY SEAT [W=20] [RMAX=400]"""
import collections
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402

rp, seat = sys.argv[1], sys.argv[2]
W = int(sys.argv[3]) if len(sys.argv) > 3 else 20
RMAX = int(sys.argv[4]) if len(sys.argv) > 4 else 400
d = decode.decode(rp, with_entities=True)
team = {}
kind = {}
for lt in d.get("lifetimes", []):
    team[lt["id"]] = lt.get("team")
    kind[lt["id"]] = lt.get("kind")
place = collections.defaultdict(collections.Counter)
lost = collections.defaultdict(collections.Counter)
for lt in d.get("lifetimes", []):
    if lt.get("team") != seat:
        continue
    b = lt.get("born")
    if b is not None and b <= RMAX:
        place[b // W][lt.get("kind")] += 1
    e = lt.get("died")
    if e is not None and e <= RMAX:
        lost[e // W][lt.get("kind")] += 1
rows = d["rounds"]
lw = seat
for w in range(0, RMAX // W + 1):
    r1 = min(len(rows) - 1, (w + 1) * W - 1)
    r0 = max(0, w * W - 1)
    if r0 >= len(rows):
        break
    ti = rows[r1][lw]["titanium"]
    col = rows[r1][lw]["titanium_collected"] - rows[r0][lw]["titanium_collected"]
    print("r%3d-%3d ti=%4d col=%4d +%s -%s" % (w * W, (w + 1) * W - 1, ti, col,
                                             dict(place[w]), dict(lost[w])))
