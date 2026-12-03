"""Own buildings on own core side tiles (the 8 tiles orthogonally next to the 2x2 core: the inlets) placed by round
300, per team. Question (2026-12-03): on fano v114 vs Clankers our only line stopped at (3,6) when our own spike stood on
(3,5), a core side tile, at r40 (20 Ti collected in 1000 rounds). Do top teams keep turrets off their inlets?
  python3 -I core_side.py SRV_DIR MI_DIR   (SRV_DIR/<id8>_<g>.r26, MI_DIR/mi_<matchid>.json)"""
import collections
import glob
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
from render import Game  # noqa: E402

srv, mid = sys.argv[1], sys.argv[2]
agg = collections.defaultdict(collections.Counter)
for p in sorted(glob.glob(os.path.join(srv, "*.r26"))):
    k = os.path.basename(p)[:8]
    mi = glob.glob(os.path.join(mid, "mi_%s*.json" % k))
    if not mi:
        continue
    m = json.load(open(mi[0]))["match"]
    names = {"A": "%s v%s" % (m.get("teamAName"), m.get("teamAVersion")), "B": "%s v%s" % (m.get("teamBName"), m.get("teamBVersion"))}
    g = Game(p)
    for c in g.d["header"]["cores"]:
        t = c["team"]
        cx, cy = c["pos"]
        core = {(cx + i, cy + j) for i in (0, 1) for j in (0, 1)}
        side = {(x + dx, y + dy) for (x, y) in core for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))} - core
        a = agg[names[t]]
        a["games"] += 1
        on = set()
        for e in g.d["events"]:
            if e[1] == "place" and e[3] == t and (e[5], e[6]) in side and e[0] <= 300:
                a[e[4]] += 1
                if e[4] in ("spike", "barrier", "sentinel", "gunner", "launcher"):
                    on.add((e[5], e[6]))
        a["games_with_block"] += bool(on)
print("team               games  per game by r300 on own core side tiles: spike barrier sentinel conveyor | games with any block")
for nm, a in sorted(agg.items(), key=lambda x: -x[1]["games"]):
    n = a["games"]
    print("%-20s %4d   %5.2f %5.2f %5.2f %5.2f | %3.0f%%" % (nm[:20], n, a["spike"] / n, a["barrier"] / n, a["sentinel"] / n,
                                                     a["conveyor"] / n, 100 * a["games_with_block"] / n))
