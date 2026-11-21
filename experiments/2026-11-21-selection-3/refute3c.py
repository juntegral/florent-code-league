#!/usr/bin/env python3
"""Refutation check R2c of docs/selection-argument-3.md section H: what stood around the "bare" shooters? Same games and
rules as calc3.py; written before any v12 code or game.

  python3 -I experiments/2026-11-21-selection-3/refute3c.py > experiments/2026-11-21-selection-3/refute3c.txt

Per eligible shooter (thresholds3.py B1), per bare round (no spike of ours on its 8 neighbours, no gunner of ours in line
geometry; refute3b.py):
  free      neighbour tiles (of the 8) inside the map, not a wall (header digit 1) or void (5), holding no building;
  free0     bare rounds with free == 0 (no spike spot exists: bots/v11/defend.py:142-151);
  ebot      free tiles with an enemy builder standing on them (a spike cannot be built on a tile with a bot: R-BLD-02,
            only a conveyor can); freebot0 = bare rounds where every free tile holds an enemy builder;
  ours_adj  bare rounds with a builder of ours within Chebyshev 2 of the shooter (beside one of its neighbour tiles);
  ti        our titanium that round: rounds with titanium < 40 (a spike at scale 1.0 plus the 20 kept: defend.py:142),
            40-99, >= 100.
  core_heal bare rounds in which a builder of ours healed our core (the turn went to emergency, bots/v11/builder.py:1304,
            which runs only when defend returned False)."""
import collections
import multiprocessing as mp
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import calc3  # noqa: E402
from calc3 import rr, games_v11, dissect_games  # noqa: E402
from calc3e import lined  # noqa: E402


def paths(D, team, N):
    pos = collections.defaultdict(set)
    for lf in D["lifetimes"]:
        if lf["kind"] != "builder_bot" or lf["team"] != team:
            continue
        pts = lf.get("path") or [[lf["born"], lf["x"], lf["y"]]]
        end = lf["died"] if lf.get("died") is not None else N
        for i, (r0, x, y) in enumerate(pts):
            r1 = pts[i + 1][0] if i + 1 < len(pts) else end
            for r in range(r0, min(r1, N)):
                pos[r].add((x, y))
    return pos


def one(g):
    if g["map"] in calc3.SEALED:
        raise SystemExit("sealed map")
    path = rr.open_game(g)
    s = rr.cached_series(g)
    R = s["rows"]
    N = len(R)
    us = g["us"]
    them = "B" if us == "A" else "A"
    core = tuple(s["cores"][us])
    ctiles = set((core[0] + a, core[1] + b) for a in (0, 1) for b in (0, 1))
    D = rr.decode.decode(path, with_entities=True)
    rows = D["header"]["rows"]
    Hh = len(rows)
    Ww = len(rows[0])
    ev_by = collections.defaultdict(list)
    for e in D["events"]:
        ev_by[e[0]].append(e)
    upos = paths(D, us, N)
    epos = paths(D, them, N)
    tile = {}
    myspk = {}
    mygun = {}
    sh = {}
    for r in range(N):
        coreheal = False
        for e in ev_by.get(r, []):
            k = e[1]
            if k == "place":
                _, _, bid, t, kind, x, y, h = e
                if kind in ("builder_bot", "core"):
                    continue
                tile[(x, y)] = (bid, kind, t)
                if t == us and kind == "spike":
                    myspk[bid] = (x, y)
                if t == us and kind == "gunner":
                    mygun[bid] = (x, y)
            elif k == "fire" and e[2] == them and e[3] == "sentinel" and (e[6], e[7]) in ctiles:
                b = tile.get((e[4], e[5]))
                if b is not None and b[0] not in sh:
                    sh[b[0]] = {"x": e[4], "y": e[5], "f0": r, "gone": None, "bare": 0, "free0": 0, "freebot0": 0, "ours_adj": 0,
                                "ti": [0, 0, 0], "coreheal": 0, "free_sum": 0, "ebot_sum": 0}
            elif k == "heal" and e[3] == us and (e[6], e[7]) in ctiles:
                coreheal = True
            elif k == "remove":
                _, _, bid, t, kind, x, y = e
                if tile.get((x, y), (None,))[0] == bid:
                    del tile[(x, y)]
                myspk.pop(bid, None)
                mygun.pop(bid, None)
                if bid in sh:
                    sh[bid]["gone"] = r
        for bid, v in sh.items():
            if v["gone"] is not None:
                continue
            p = (v["x"], v["y"])
            if any(max(abs(q[0] - p[0]), abs(q[1] - p[1])) <= 1 for q in myspk.values()):
                continue
            if any(lined(q, p) for q in mygun.values()):
                continue
            v["bare"] += 1
            free = []
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    x, y = p[0] + dx, p[1] + dy
                    if (dx or dy) and 0 <= x < Ww and 0 <= y < Hh and rows[y][x] not in "15" and (x, y) not in tile:
                        free.append((x, y))
            eb = [q for q in free if q in epos[r]]
            v["free_sum"] += len(free)
            v["ebot_sum"] += len(eb)
            if not free:
                v["free0"] += 1
            elif len(eb) == len(free):
                v["freebot0"] += 1
            if any(max(abs(u[0] - p[0]), abs(u[1] - p[1])) <= 2 for u in upos[r]):
                v["ours_adj"] += 1
            ti = R[r]["us"]["ti"]
            v["ti"][0 if ti < 40 else (1 if ti < 100 else 2)] += 1
            if coreheal:
                v["coreheal"] += 1
    out = [v for v in sh.values() if (v["gone"] if v["gone"] is not None else N - 1) - v["f0"] >= 20 and v["bare"] > 0]
    return {"tag": g["tag"], "opp": g["opponent"], "map": g["map"], "sh": out}


def main():
    G = [dict(g, tag=games_v11.NAME[g["version"]]) for g in games_v11.games()]
    G += [dict(g, tag="v11d") for g in dissect_games.games()]
    G = [g for g in G if g["map"] != calc3.ECO]
    with mp.Pool(4) as p:
        O = p.map(one, G)
    for t in ("v11", "v10", "v4d"):
        S = [(o, v) for o in O if o["tag"] == t for v in o["sh"]]
        if not S:
            continue
        tot = lambda k: sum(v[k] for o, v in S)
        b = tot("bare")
        print("%-4s bare rounds %5d | no free neighbour tile %5d | every free tile under an enemy builder %4d | mean free tiles %.2f, mean with an enemy builder %.2f | a builder of ours within Chebyshev 2 %5d | titanium < 40: %5d, 40-99: %5d, >= 100: %5d | rounds with a core heal of ours %5d" % (
            t, b, tot("free0"), tot("freebot0"), tot("free_sum") / b, tot("ebot_sum") / b, tot("ours_adj"),
            sum(v["ti"][0] for o, v in S), sum(v["ti"][1] for o, v in S), sum(v["ti"][2] for o, v in S), tot("coreheal")))
        if t == "v11":
            for o, v in S:
                if v["bare"] >= 10:
                    print("       %-9s %-8s f0 r%d bare %3d | free0 %3d freebot0 %3d mean free %.1f | ours within 2: %3d | ti <40 %3d, 40-99 %3d, >=100 %3d | core-heal rounds %3d" % (
                        o["opp"][:9], o["map"], v["f0"], v["bare"], v["free0"], v["freebot0"], v["free_sum"] / v["bare"], v["ours_adj"],
                        v["ti"][0], v["ti"][1], v["ti"][2], v["coreheal"]))


if __name__ == "__main__":
    main()
