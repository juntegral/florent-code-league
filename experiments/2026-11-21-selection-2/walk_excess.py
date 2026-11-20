#!/usr/bin/env python3
"""Baseline for the walk and arrival predictions of docs/selection-argument-2.md (v4d band games and the v10 server games,
combat maps, games with a GO). Per game:
  t1      first round of the GO phase with arrived >= 1 in our store (plan.plan_rows), None when nobody arrived before PLACE
          or the end;  tall = first round with arrived == squad size.
  D       walking distance on the true terrain (header rows: 1 wall and 5 void impassable; both core blocks impassable;
          buildings ignored) from each squad member's tile at GO to the nearest tile at Chebyshev 6..7 from the enemy core
          block (squad.rally_goals); squad members = the numbers of the squad mask at GO+1, ids from store slots 2/3
          (scene_server.extras' mapping). Dmin = the smallest over the squad, Dmax the largest.
  excess1 = (t1 - GO) - Dmin - 2     (2 = one round for the report slot, one for the core's store: R-STORE-03)
  wait    = rounds from t1 to PLACE (or the end) with reason wait-arrival
  python3 -I experiments/2026-11-21-selection-2/walk_excess.py > experiments/2026-11-21-selection-2/walk_excess.txt"""
import os
import sys
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
for d in ("2026-11-20-replay-reading", "2026-11-21-v10-local", "2026-11-21-v10-server"):
    sys.path.insert(0, os.path.join(ROOT, "experiments", d))
import plan  # noqa: E402
import rr  # noqa: E402
import scene_server  # noqa: E402

decode = rr.decode


def cheb_block(x, y, ex, ey):
    return max(max(ex - x, 0, x - (ex + 1)), max(ey - y, 0, y - (ey + 1)))


def bfs(rows, blocked, start, goals):
    H = len(rows)
    W = len(rows[0])
    seen = {start: 0}
    dq = deque([start])
    while dq:
        u = dq.popleft()
        if u in goals:
            return seen[u]
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            v = (u[0] + dx, u[1] + dy)
            if 0 <= v[0] < W and 0 <= v[1] < H and v not in seen and rows[v[1]][v[0]] not in "15" and v not in blocked:
                seen[v] = seen[u] + 1
                dq.append(v)
    return None


def one(g):
    if g["map"] in scene_server.SEALED or g["map"] in ("oresund", "inari"):
        return None
    try:
        path = rr.open_game(g)
    except rr.Refused:
        return None
    rows = plan.plan_rows(g)
    go = next((x["r"] for x in rows if x["phase"] == 1), None)
    if go is None:
        return None
    us = g["us"]
    them = "B" if us == "A" else "A"
    pl = next((x["r"] for x in rows if x["phase"] is not None and x["phase"] >= 2), None)
    end = pl if pl is not None else len(rows)
    seg = [x for x in rows[go:end] if x["phase"] == 1]
    t1 = next((x["r"] for x in seg if x["arrived"] >= 1), None)
    tall = next((x["r"] for x in seg if x["squad"] and x["arrived"] >= x["squad"]), None)
    wait = sum(1 for x in seg if x["why"] == "wait-arrival")
    D = decode.decode(path, with_entities=True)
    st = plan.store(path, us)
    oc = next(c for c in D["header"]["cores"] if c["team"] == us)["pos"]
    ec = next(c for c in D["header"]["cores"] if c["team"] == them)["pos"]
    tiles = D["header"]["rows"]
    blocked = set((c[0] + a, c[1] + b) for c in (oc, ec) for a in (0, 1) for b in (0, 1))
    goals = set((x, y) for y in range(len(tiles)) for x in range(len(tiles[0]))
                if 6 <= cheb_block(x, y, ec[0], ec[1]) <= 7 and tiles[y][x] not in "15")
    mask = (st[min(go + 1, len(st) - 1)] or [0] * 16)[11] & 127
    num_id = {}
    last = None
    for r, c in enumerate(st[:go + 2]):
        if c and c[2] and (c[2], c[3] & 63) != last:
            last = (c[2], c[3] & 63)
            num_id[c[3] & 63] = c[2]
    life32 = {lf["id"] & 0xFFFFFFFF: lf for lf in D["lifetimes"] if lf["team"] == us and lf["kind"] == "builder_bot"}
    ds = []
    for n in range(7):
        if not (mask >> n) & 1 or n not in num_id or num_id[n] not in life32:
            continue
        lf = life32[num_id[n]]
        x, y = lf["x"], lf["y"]
        for q in lf.get("path") or []:
            if q[0] > go:
                break
            x, y = q[1], q[2]
        d = bfs(tiles, blocked, (x, y), goals)
        if d is not None:
            ds.append(d)
    if not ds:
        return None
    return {"ver": g["version"], "opp": g["opponent"], "map": g["map"], "won": g["won"], "go": go, "place": pl, "t1": t1,
            "tall": tall, "wait": wait, "dmin": min(ds), "dmax": max(ds), "nsq": bin(mask).count("1"), "nd": len(ds),
            "end": len(rows) - 1}


def med(v):
    v = sorted(v)
    return None if not v else v[len(v) // 2]


def main():
    import multiprocessing as mp
    with mp.Pool(2) as pool:
        res = [o for o in pool.map(one, scene_server.games()) if o is not None]
    for ver, name in ((9, "v10"), (5, "v4d")):
        R = [o for o in res if o["ver"] == ver]
        print("==== %s games with a GO and squad positions %d" % (name, len(R)))
        for key in ("map", "opp"):
            for k in sorted(set(o[key] for o in R)) + ["ALL"]:
                S = [o for o in R if k == "ALL" or o[key] == k]
                A = [o for o in S if o["t1"] is not None]
                ex = [o["t1"] - o["go"] - o["dmin"] - 2 for o in A]
                print("  %-4s %-12s games %3d | Dmin median %s, Dmax median %s | someone arrived %3d (never %d) | t1-GO median %s | "
                      "excess1 median %s, <=5 in %d, <=10 in %d, >20 in %d | everyone arrived before PLACE/end %d | wait-arrival rounds "
                      "median %s, >= 8 in %d" % (
                          key, k[:12], len(S), med([o["dmin"] for o in S]), med([o["dmax"] for o in S]), len(A), len(S) - len(A),
                          med([o["t1"] - o["go"] for o in A]), med(ex), sum(1 for e in ex if e <= 5), sum(1 for e in ex if e <= 10),
                          sum(1 for e in ex if e > 20), sum(1 for o in S if o["tall"] is not None), med([o["wait"] for o in A]),
                          sum(1 for o in A if o["wait"] >= 8)))
            if key == "map":
                print()


if __name__ == "__main__":
    main()
