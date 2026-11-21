#!/usr/bin/env python3
"""Refutation check R2b of docs/selection-argument-3.md section H: were the "bare" shooters (refute3.py class B: on no
gunner cover, no spike of ours beside them) ever seen by a builder of ours, and was a nearer uncovered enemy turret
standing? Same games and rules as calc3.py; written before any v12 code or game.

  python3 -I experiments/2026-11-21-selection-3/refute3b.py > experiments/2026-11-21-selection-3/refute3b.txt

Per eligible shooter (thresholds3.py B1) and per bare round (no spike of ours on its 8 neighbours, no gunner of ours in
line geometry):
  seen_now     a builder of ours stands within r^2 20 of it that round (builder vision, doc:1366);
  seen_ever    some builder of ours stood within r^2 20 of it in this or an earlier round since it was placed (the bot
               keeps enemy turrets in its map memory once seen; whether builders share them is not read here);
  near14       a builder of ours stands within Chebyshev 14 of our core block that round (bots/v11/defend.py:120: a builder
               farther than heal_radius 8 + 6 from the core does not answer);
  nearer       another enemy sentinel/gunner within turret_r2 50 of our core centre with no spike of ours beside it and no
               gunner of ours in line stands nearer (Manhattan) to every builder of ours that is within Chebyshev 14 of the
               core (bots/v11/defend.py:126-127 answers only the nearest open threat).
Core vision: every shooter is within r^2 32 of a core tile when it fires (doc:1090), inside the core's r^2 36 (doc:1366)."""
import collections
import multiprocessing as mp
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import calc3  # noqa: E402
from calc3 import cheb_block, rr, games_v11, dissect_games  # noqa: E402
from calc3e import lined  # noqa: E402


def one(g):
    if g["map"] in calc3.SEALED:
        raise SystemExit("sealed map")
    path = rr.open_game(g)
    s = rr.cached_series(g)
    N = len(s["rows"])
    us = g["us"]
    them = "B" if us == "A" else "A"
    core = tuple(s["cores"][us])
    ctiles = set((core[0] + a, core[1] + b) for a in (0, 1) for b in (0, 1))
    D = rr.decode.decode(path, with_entities=True)
    ev_by = collections.defaultdict(list)
    for e in D["events"]:
        ev_by[e[0]].append(e)
    upos = collections.defaultdict(list)
    for lf in D["lifetimes"]:
        if lf["kind"] != "builder_bot" or lf["team"] != us:
            continue
        pts = lf.get("path") or [[lf["born"], lf["x"], lf["y"]]]
        end = lf["died"] if lf.get("died") is not None else N
        for i, (r0, x, y) in enumerate(pts):
            r1 = pts[i + 1][0] if i + 1 < len(pts) else end
            for r in range(r0, min(r1, N)):
                upos[r].append((x, y))
    tile = {}
    myspk = {}
    mygun = {}
    etur = {}       # id -> [x, y, kind, seen_ever]
    sh = {}
    for r in range(N):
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
                if t == them and kind in ("sentinel", "gunner"):
                    etur[bid] = [x, y, kind, False]
            elif k == "fire" and e[2] == them and e[3] == "sentinel" and (e[6], e[7]) in ctiles:
                b = tile.get((e[4], e[5]))
                if b is not None and b[0] not in sh:
                    sh[b[0]] = {"f0": r, "gone": None, "bare": 0, "seen_now": 0, "seen_ever": 0, "near14": 0, "nearer": 0}
            elif k == "remove":
                _, _, bid, t, kind, x, y = e
                if tile.get((x, y), (None,))[0] == bid:
                    del tile[(x, y)]
                myspk.pop(bid, None)
                mygun.pop(bid, None)
                etur.pop(bid, None)
                if bid in sh:
                    sh[bid]["gone"] = r
        U = upos.get(r, [])
        home = [u for u in U if cheb_block(u, core) <= 14]
        openset = {}
        for bid, v in etur.items():
            p = (v[0], v[1])
            if any((u[0] - p[0]) ** 2 + (u[1] - p[1]) ** 2 <= 20 for u in U):
                v[3] = True
            if (p[0] - core[0] - 0.5) ** 2 + (p[1] - core[1] - 0.5) ** 2 > 50:
                continue
            if any(max(abs(q[0] - p[0]), abs(q[1] - p[1])) <= 1 for q in myspk.values()):
                continue
            if any(lined(q, p) for q in mygun.values()):
                continue
            openset[bid] = p
        for bid, v in sh.items():
            if v["gone"] is not None or bid not in openset:
                continue
            p = openset[bid]
            v["bare"] += 1
            if any((u[0] - p[0]) ** 2 + (u[1] - p[1]) ** 2 <= 20 for u in U):
                v["seen_now"] += 1
            if bid in etur and etur[bid][3]:
                v["seen_ever"] += 1
            if home:
                v["near14"] += 1
                if all(any(abs(q[0] - u[0]) + abs(q[1] - u[1]) < abs(p[0] - u[0]) + abs(p[1] - u[1]) for b2, q in openset.items() if b2 != bid)
                       for u in home):
                    v["nearer"] += 1
    out = []
    for v in sh.values():
        if (v["gone"] if v["gone"] is not None else N - 1) - v["f0"] >= 20:
            out.append(v)
    return {"tag": g["tag"], "opp": g["opponent"], "map": g["map"], "sh": out}


def main():
    G = [dict(g, tag=games_v11.NAME[g["version"]]) for g in games_v11.games()]
    G += [dict(g, tag="v11d") for g in dissect_games.games()]
    G = [g for g in G if g["map"] != calc3.ECO]
    with mp.Pool(4) as p:
        O = p.map(one, G)
    for t in ("v11", "v10", "v4d"):
        S = [(o, v) for o in O if o["tag"] == t for v in o["sh"] if v["bare"] > 0]
        if not S:
            continue
        tot = lambda k: sum(v[k] for o, v in S)
        print("%-4s eligible shooters with bare rounds %3d | bare rounds %5d: a builder of ours sees it that round %5d, seen by a builder before or then %5d, a builder of ours within Chebyshev 14 of the core %5d, a nearer open threat for every such builder %5d" % (
            t, len(S), tot("bare"), tot("seen_now"), tot("seen_ever"), tot("near14"), tot("nearer")))
        never = [(o, v) for o, v in S if v["seen_ever"] == 0]
        print("     shooters never seen by a builder of ours during their bare rounds: %d (bare rounds %d)" % (len(never), sum(v["bare"] for o, v in never)))
        if t == "v11":
            for o, v in S:
                if v["bare"] >= 10:
                    print("       %-9s %-8s f0 r%d bare %d | seen now %d, seen ever %d, home builder %d, nearer open threat %d" % (
                        o["opp"][:9], o["map"], v["f0"], v["bare"], v["seen_now"], v["seen_ever"], v["near14"], v["nearer"]))


if __name__ == "__main__":
    main()
