"""Threat-map stand mines (bots/v16/standmine.py) against HEAD in local replays. Standard library only.
  python3 -I experiments/2026-12-04-threatmap/eval.py REPLAY...   (file ..._<SEAT>.r26 or ..._<SEAT>_<seed>.replay26, SEAT = ours)
Per game: result, turns, our Ti collected at r200 / r400 (titanium_collected, -1 when the game ended earlier), our line
pieces (conveyor / harvester / splitter) removed in a round an enemy spike within Chebyshev 1 fired (spikes.py rule,
experiments/2026-12-04-v148econ), our mines laid, enemy builders killed by our mines, our builders killed by their
mines."""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
from decode import decode  # noqa: E402

LINE = ("conveyor", "harvester", "splitter")


def ch(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


for path in sys.argv[1:]:
    base = os.path.basename(path).rsplit(".", 1)[0]
    us = re.findall(r"_([AB])(?:_\d+)?$", base)[-1]
    th = "B" if us == "A" else "A"
    d = decode(path, with_entities=True)
    ev, life, rows = d["events"], d["lifetimes"], d["rounds"]
    byr = {}
    for e in ev:
        byr.setdefault(e[0], []).append(e)
    lk = us
    ti = []
    for R in (200, 400):
        ti.append(rows[R - 1][lk]["titanium_collected"] if len(rows) >= R else -1)
    spk = 0
    for e in ev:
        if e[1] != "remove" or e[3] != us or e[4] not in LINE:
            continue
        if any(f[1] == "fire" and f[2] == th and f[3] == "spike" and ch((f[4], f[5]), (e[5], e[6])) <= 1
               for f in byr.get(e[0], ())):
            spk += 1
    place = {e[2]: e for e in ev if e[1] == "place"}
    laid = sum(1 for e in place.values() if e[3] == us and e[4] == "mine")
    kills = sum(1 for e in ev if e[1] == "mine" and e[2] in place and place[e[2]][3] == us)
    lost = sum(1 for e in ev if e[1] == "mine" and e[2] in place and place[e[2]][3] == th)
    res = d["result"]
    print("%-28s %s %-18s r%-4d Ti@200 %5d Ti@400 %5d | line lost to spikes %3d | mines laid %2d kill %d | our builders "
          "on their mines %d" % (base, "W" if res["winner"] == us else "L", res["win_condition"], res["turns"], ti[0],
                                 ti[1], spk, laid, kills, lost))
