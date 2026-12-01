#!/usr/bin/env python3
"""Mechanism check on local fano seat-B replays vs a Fable puppet (or any): the enemy r0 builder (Fable's thrown
rusher) - landing, death round and cause (spike hits / mine), its builds on my half; every enemy spike / gunner /
sentinel on my half by r150 (builder's birth round); my DL land.intercept marks (round, tile); Ti collected us/them r100
/ r150; my harvesters alive at r150.  python3 -I fabcheck.py SEAT REPLAY [REPLAY...]"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "tools", "replay"))
import decode as D  # noqa: E402

us = sys.argv[1]
th = "B" if us == "A" else "A"
for p in sys.argv[2:]:
    d = D.decode(p, with_entities=True)
    cores = {c["team"]: tuple(c["pos"]) for c in d["header"]["cores"]}
    C, E = cores[us], cores[th]

    def ours(x, y):
        return abs(x - C[0]) + abs(y - C[1]) < abs(x - E[0]) + abs(y - E[1])
    life = d["lifetimes"]
    byid = {l["id"]: l for l in life}
    rus = [l for l in life if l["team"] == th and l["kind"] == "builder_bot" and l["born"] == 0]
    rus = rus[0] if rus else None
    hits = mine = None
    if rus:
        hits = sum(1 for e in d["events"] if e[1] == "damage" and e[2] == rus["id"] and e[7] == -12)
        mine = [e[0] for e in d["events"] if e[1] == "mine" and e[3] == rus["id"]]
    placed = {(e[0], e[5], e[6]): e[4] for e in d["events"] if e[1] == "place"}
    rb = []
    tur = []
    for e in d["events"]:
        if e[1] == "build_action" and e[3] == th and e[0] <= 150 and ours(e[6], e[7]):
            k = placed.get((e[0], e[6], e[7]))
            if k in ("spike", "gunner", "sentinel"):
                b = byid.get(e[2])
                tur.append("r%d %s(%d,%d)b%s" % (e[0], k[:2], e[6], e[7], b["born"] if b else "?"))
    marks = []
    for e in d["events"]:
        if e[1] == "stdout" and e[3] == us and "DL land.intercept" in e[5]:
            for line in e[5].splitlines():
                if "DL land.intercept" in line:
                    marks.append("r%d %s" % (e[0], " ".join(line.split()[2:3] + [w for w in line.split() if w.startswith(("at=", "foe="))])))
    rounds = d["rounds"]
    n = len(rounds)

    def ti(r, t):
        return rounds[min(r, n - 1)][t]["titanium_collected"]
    hv = [l for l in life if l["team"] == us and l["kind"] == "harvester" and l["born"] <= 150 and
          (l["died"] is None or l["died"] > 150)]
    res = d["result"]
    print("%s | %s %s r%d | rusher %s died %s spike-hits %s mine %s | their turrets my half <=r150: %s | Ti r100 %d/%d r150 %d/%d | my harvesters alive r150 %d | marks %s" % (
        os.path.basename(p), "W" if res["winner"] == us else "L", res["win_condition"], n - 1,
        "(%d,%d)" % (rus["x"], rus["y"]) if rus else "-", rus["died"] if rus else "-", hits, mine,
        " ".join(tur[:8]), ti(100, us), ti(100, th), ti(150, us), ti(150, th), len(hv), "; ".join(marks[:6])))
