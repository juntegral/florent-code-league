#!/usr/bin/env python3
"""Big O senja, v11 (7f7483dd game 1): GO r36 but PLACE only at r286 while stock and titanium were above the gates from r46
(rr.milestones, series). What held PLACE: per 20 rounds the store squad word (mask bits 0-6, arrived bits 16-18), the squad
builders' positions and distance to the enemy core, and enemy buildings within 2 tiles of each squad builder. Compared
with v10's game on the same block (04c00b6d game 1).
  python3 -I experiments/2026-11-21-v11-server/senja_walk.py > senja_walk.txt"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import games_v11  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-21-v10-local"))
import rr  # noqa: E402
import scene  # noqa: E402

for gid in ("7f7483dd-2361-4e6e-8a7f-1162531b246a_1", "04c00b6d-3f2c-4bb9-a657-5a2cb68c031c_1"):
    g = next(x for x in games_v11.games() if x["gid"] == gid)
    path = rr.open_game(g)
    us = g["us"]
    them = "B" if us == "A" else "A"
    rp = rr.decode.read_replay(path)
    D = rr.decode.decode(path, with_entities=True)
    st = scene.store_series(rp, us)
    ec = next(c for c in D["header"]["cores"] if c["team"] == them)["pos"]
    num = {}
    for c in st:
        if c[2]:
            num[c[2]] = c[3] & 63
    life = [lf for lf in D["lifetimes"] if lf["team"] == us and lf["kind"] == "builder_bot"]

    def pos(lf, r):
        x, y = lf["x"], lf["y"]
        for pr, px, py in lf.get("path", []):
            if pr > r:
                break
            x, y = px, py
        return x, y
    occ = {}
    ev_by = {}
    for e in D["events"]:
        ev_by.setdefault(e[0], []).append(e)
    print("==== %s %s %s, enemy core %s, end r%d" % (games_v11.NAME[g["version"]], g["map"], gid[:8], ec, len(st) - 1))
    for r in range(len(st)):
        for e in ev_by.get(r, []):
            if e[1] == "place" and e[4] not in ("builder_bot", "core"):
                occ[(e[5], e[6])] = (e[3], e[4])
            elif e[1] == "remove":
                occ.pop((e[5], e[6]), None)
        if r < 30 or r % 20 or r > 300:
            continue
        h, q = st[r][0], st[r][11]
        mask = [i for i in range(7) if (q & 127) >> i & 1]
        arr = (q >> 16) & 7
        sq = []
        for lf in life:
            n = num.get(lf["id"] & 0xFFFFFFFF)
            if n in mask and lf["born"] <= r and (lf["died"] is None or lf["died"] > r):
                x, y = pos(lf, r)
                near = sorted(set(k for (bx, by), (t, k) in occ.items() if t == them and abs(bx - x) <= 2 and abs(by - y) <= 2))
                sq.append("#%d@(%d,%d) d%d %s" % (n, x, y, abs(x - ec[0]) + abs(y - ec[1]), near))
        print("r%d phase %d squad %s arrived %d | %s" % (r, (h >> 18) & 7, mask, arr, " ; ".join(sq)))
