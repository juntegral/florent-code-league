"""Mines per team in server replays: mines laid by r100/r300 (and within Chebyshev 6 of the own core), enemy builders
killed by them; and for each killing mine of a non-meowsaurus team: rounds from laying to the kill, the nearest enemy
builder at laying (Chebyshev), whether an own harvester/conveyor stood within 1, distance to both cores. Question
(2026-12-03): we lose 2.6 builders a game to mines and kill none with ours; how do top teams set up their kills?
  python3 -I mine_kills.py SRV_DIR MI_DIR"""
import collections
import glob
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
from render import Game  # noqa: E402

srv, mid = sys.argv[1], sys.argv[2]
agg = collections.defaultdict(collections.Counter)
rows = collections.defaultdict(list)
for p in sorted(glob.glob(os.path.join(srv, "*.r26"))):
    k = os.path.basename(p)[:8]
    mi = glob.glob(os.path.join(mid, "mi_%s*.json" % k))
    if not mi:
        continue
    m = json.load(open(mi[0]))["match"]
    nm = {"A": "%s v%s" % (m["teamAName"], m["teamAVersion"]), "B": "%s v%s" % (m["teamBName"], m["teamBVersion"])}
    g = Game(p)
    place = {e[2]: e for e in g.d["events"] if e[1] == "place"}
    cores = {c["team"]: c["pos"] for c in g.d["header"]["cores"]}
    for t in "AB":
        a = agg[nm[t]]
        a["g"] += 1
        cx, cy = cores[t]
        for e in place.values():
            if e[3] == t and e[4] == "mine":
                a["m100"] += e[0] <= 100
                a["m300"] += e[0] <= 300
                a["home300"] += e[0] <= 300 and max(abs(e[5] - cx), abs(e[6] - cy)) <= 6
    for e in g.d["events"]:
        if e[1] != "mine" or e[2] not in place:
            continue
        q = place[e[2]]
        t = q[3]
        o = "B" if t == "A" else "A"
        agg[nm[t]]["kills"] += 1
        if m["teamAName" if t == "A" else "teamBName"] == "meowsaurus":
            continue
        ents = g.entities(q[0])
        eb = [max(abs(u["x"] - q[5]), abs(u["y"] - q[6])) for u in ents if u["team"] == o and u["kind"] == "builder_bot"]
        own = any(u["team"] == t and u["kind"] in ("harvester", "conveyor") and max(abs(u["x"] - q[5]), abs(u["y"] - q[6])) <= 1
                  for u in ents)
        cx, cy = cores[t]
        ex, ey = cores[o]
        rows[nm[t].rsplit(" ", 1)[0]].append((e[0] - q[0], min(eb) if eb else 99, own, max(abs(q[5] - cx), abs(q[6] - cy)),
                                              max(abs(q[5] - ex), abs(q[6] - ey))))
for nm, a in sorted(agg.items(), key=lambda x: -x[1]["g"]):
    g = a["g"]
    print("%-22s %3d  mines<=r100 %.1f  <=r300 %.1f (home %.1f)  builder kills/game %.1f" % (
        nm[:22], g, a["m100"] / g, a["m300"] / g, a["home300"] / g, a["kills"] / g))
for t, L in rows.items():
    n = len(L)

    def med(f):
        return sorted(f(x) for x in L)[n // 2]
    print("%-14s kills %3d  med wait %3d  med enemy-builder dist at lay %2d  share <=2: %.0f%%  beside own econ %.0f%%  "
          "med dist own core %2d  enemy core %2d" % (t[:14], n, med(lambda x: x[0]), med(lambda x: x[1]),
                                                    100 * sum(x[1] <= 2 for x in L) / n, 100 * sum(x[2] for x in L) / n,
                                                    med(lambda x: x[3]), med(lambda x: x[4])))
