#!/usr/bin/env python3
"""Fifth count for docs/selection-argument-3.md: baselines of the scenes registered in sections F and G. Same games and
rules as calc3.py; written before any v12 code or game.

  python3 -I experiments/2026-11-21-selection-3/calc3e.py > experiments/2026-11-21-selection-3/calc3e.txt

Definitions (fixed before the first run; home = Chebyshev <= 8 from our core block; combat maps):
 E1  our gunner shots on an enemy gunner/sentinel/launcher, by h = enemy builders standing on an orthogonal neighbour of
     the target tile in that round (the tiles a heal can come from, R-HEAL-01): h = 0, 1, >= 2; in voltium (2 a shot).
 E2  phantom cover: rounds in which an enemy sentinel or gunner stands at home within turret_r2 50 of our core centre
     (bots/v11/config.py:36), no spike of ours is on its 8 neighbours, a gunner of ours is in line geometry with it (3
     straight, 2 diagonal: bots/v11/defend.py:38-52 "covered") and our ammo is below 4 (one gunner shot, doc:1070). Such a
     threat is off defend.py's list although nothing can shoot it. Games with >= 1 such round, the rounds, and how many of
     those games lost the core. Also the same with ammo >= 4 but the gunner never firing at it in that round ("idle cover":
     wrong facing or blocked line; counted per round without a shot of ours on that target).
 E3  duel baseline: our spikes placed with a live enemy spike among the 8 neighbours (defend.py's path does not do this
     on purpose; linedef.duel is off): whether we healed our spike (heals of ours on it), whether each adjacent enemy
     spike was gone within 14 rounds (4 strikes at a 4-round reload after the build round, doc:1119), split by whether the
     enemy spike was healed in that time, and the count n_e of live enemy spikes on our spike's 8 neighbours at placement.
 E4  ring: for games with an enemy barrier on our ring, the first round, the largest number of our 8 entrance tiles holding
     an enemy building at once, the round that maximum was first reached, and how many of our ring conveyors died to a
     spike (cause as calc3.py)."""
import collections
import multiprocessing as mp
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import calc3  # noqa: E402
from calc3 import cheb_block, med, rr, games_v11, dissect_games  # noqa: E402

TUR = ("gunner", "sentinel", "launcher")


def entrances(c):
    x, y = c
    return set([(x, y - 1), (x + 1, y - 1), (x, y + 2), (x + 1, y + 2), (x - 1, y), (x - 1, y + 1), (x + 2, y), (x + 2, y + 1)])


def lined(g, t):
    dx = t[0] - g[0]
    dy = t[1] - g[1]
    return (dx == 0 or dy == 0 or abs(dx) == abs(dy)) and 0 < max(abs(dx), abs(dy)) <= (3 if dx == 0 or dy == 0 else 2)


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
    ent = entrances(core)
    ring = set((core[0] + a, core[1] + b) for a in (-1, 0, 1, 2) for b in (-1, 0, 1, 2)) - set(
        (core[0] + a, core[1] + b) for a in (0, 1) for b in (0, 1))
    D = rr.decode.decode(path, with_entities=True)
    ev_by = collections.defaultdict(list)
    for e in D["events"]:
        ev_by[e[0]].append(e)
    # enemy builder positions per round from the paths
    epos = collections.defaultdict(set)
    for lf in D["lifetimes"]:
        if lf["kind"] != "builder_bot" or lf["team"] != them:
            continue
        pts = lf.get("path") or [[lf["born"], lf["x"], lf["y"]]]
        end = lf["died"] if lf.get("died") is not None else N
        for i, (r0, x, y) in enumerate(pts):
            r1 = pts[i + 1][0] if i + 1 < len(pts) else end
            for r in range(r0, min(r1, N)):
                epos[r].add((x, y))
    tile = {}
    etur = {}      # id -> (x, y, kind)
    espk = {}      # id -> [x, y, healed_rounds list, gone]
    myspk = {}     # id -> (x, y)
    mygun = {}
    shots = collections.Counter()
    phantom = 0
    idle = 0
    duels = []
    duel_live = {}
    bar_first = None
    mx_ent = 0
    mx_r = None
    ring_conv_spiked = 0
    dmg_prev = set()
    for r in range(N):
        evs = ev_by.get(r, [])
        dmg = set(e[2] for e in evs if e[1] == "damage")
        shot_at = set()
        for e in evs:
            k = e[1]
            if k == "place":
                _, _, bid, t, kind, x, y, h = e
                if kind in ("builder_bot", "core"):
                    continue
                tile[(x, y)] = (bid, kind, t)
                if t == them and kind in TUR and cheb_block((x, y), core) <= 8:
                    etur[bid] = (x, y, kind)
                if t == them and kind == "spike":
                    espk[bid] = [x, y, [], None]
                if t == them and kind == "barrier" and (x, y) in ring and bar_first is None:
                    bar_first = r
                if t == us and kind == "gunner":
                    mygun[bid] = (x, y)
                if t == us and kind == "spike":
                    myspk[bid] = (x, y)
                    adj = [i for i, v in espk.items() if v[3] is None and max(abs(v[0] - x), abs(v[1] - y)) <= 1]
                    if adj:
                        d = {"r": r, "ne": len(adj), "adj": adj, "heals": 0, "gone": None, "id": bid}
                        duels.append(d)
                        duel_live[bid] = d
            elif k == "fire" and e[2] == us and e[3] == "gunner":
                b = tile.get((e[6], e[7]))
                if b and b[2] == them and b[1] in TUR:
                    h = sum(1 for (dx, dy) in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (e[6] + dx, e[7] + dy) in epos[r])
                    shots[min(h, 2)] += 1
                    shot_at.add(b[0])
            elif k == "heal":
                b = tile.get((e[6], e[7]))
                if e[3] == them and b and b[0] in espk:
                    espk[b[0]][2].append(r)
                if e[3] == us and b and b[0] in duel_live:
                    duel_live[b[0]]["heals"] += 1
            elif k == "remove":
                _, _, bid, t, kind, x, y = e
                if tile.get((x, y), (None,))[0] == bid:
                    del tile[(x, y)]
                etur.pop(bid, None)
                mygun.pop(bid, None)
                myspk.pop(bid, None)
                if bid in espk:
                    espk[bid][3] = r
                if bid in duel_live:
                    duel_live.pop(bid)["gone"] = r
                if t == us and kind == "conveyor" and (x, y) in ring and (bid in dmg or bid in dmg_prev):
                    if any(e2[1] == "fire" and e2[2] == them and e2[3] == "spike" and max(abs(e2[4] - x), abs(e2[5] - y)) <= 1
                           for q in (r - 1, r) for e2 in ev_by.get(q, [])):
                        ring_conv_spiked += 1
        dmg_prev = dmg
        ammo = R[r]["us"]["ammo"]
        for bid, (x, y, kind) in etur.items():
            if kind == "launcher" or (x - core[0] - 0.5) ** 2 + (y - core[1] - 0.5) ** 2 > 50:
                continue
            if any(max(abs(p[0] - x), abs(p[1] - y)) <= 1 for p in myspk.values()):
                continue
            if any(lined(gp, (x, y)) for gp in mygun.values()):
                if ammo < 4:
                    phantom += 1
                elif bid not in shot_at:
                    idle += 1
        n = sum(1 for p in ent if tile.get(p, (0, 0, None))[2] == them)
        if n > mx_ent:
            mx_ent = n
            mx_r = r
    dz = []
    for d in duels:
        for i in d["adj"]:
            v = espk[i]
            gone14 = v[3] is not None and v[3] <= d["r"] + 14
            healed = any(d["r"] <= q <= d["r"] + 14 for q in v[2])
            dz.append((d["ne"], d["heals"] > 0, healed, gone14, None if d["gone"] is None else d["gone"] - d["r"]))
    lost = (not g["won"]) and s["win_condition"] == "core_destroyed"
    return {"tag": g["tag"], "opp": g["opponent"], "map": g["map"], "won": g["won"], "lost_core": lost, "shots": dict(shots),
            "phantom": phantom, "idle": idle, "duel": dz, "bar_first": bar_first, "mx_ent": mx_ent, "mx_r": mx_r,
            "ring_conv_spiked": ring_conv_spiked}


def main():
    G = [dict(g, tag=games_v11.NAME[g["version"]]) for g in games_v11.games()]
    G += [dict(g, tag="v11d") for g in dissect_games.games()]
    G = [g for g in G if g["map"] != calc3.ECO]
    with mp.Pool(4) as p:
        O = p.map(one, G)
    tags = ("v11", "v11d", "v10", "v4d")
    opps = sorted(set(o["opp"] for o in O))
    print("combat games %d" % len(O))
    print("\n== E1 our gunner shots on enemy turrets by h (enemy builders on the target's orthogonal neighbours that round)")
    for t in tags:
        S = [o for o in O if o["tag"] == t]
        c = collections.Counter()
        for o in S:
            c.update(o["shots"])
        tot = sum(c.values())
        print("ALL %-4s shots %5d: h=0 %5d, h=1 %4d, h>=2 %4d | voltium on h>=1: %d, on h>=2: %d | games with a shot at h>=1: %d (W %d), at h>=2: %d (W %d)" % (
            t, tot, c.get(0, 0), c.get(1, 0), c.get(2, 0), 2 * (c.get(1, 0) + c.get(2, 0)), 2 * c.get(2, 0),
            sum(1 for o in S if o["shots"].get(1, 0) + o["shots"].get(2, 0)), sum(o["won"] for o in S if o["shots"].get(1, 0) + o["shots"].get(2, 0)),
            sum(1 for o in S if o["shots"].get(2, 0)), sum(o["won"] for o in S if o["shots"].get(2, 0))))
        for op in opps:
            X = [o for o in S if o["opp"] == op]
            c = collections.Counter()
            for o in X:
                c.update(o["shots"])
            if sum(c.values()):
                print("   %-22s shots %5d: h=0 %5d, h=1 %4d, h>=2 %4d" % (op[:22], sum(c.values()), c.get(0, 0), c.get(1, 0), c.get(2, 0)))

    print("\n== E2 phantom cover (a gunner of ours 'covers' an enemy sentinel/gunner, no spike of ours beside it, ammo < 4)")
    for t in tags:
        S = [o for o in O if o["tag"] == t]
        P = [o for o in S if o["phantom"]]
        Id = [o for o in S if o["idle"]]
        print("ALL %-4s games %3d | phantom-cover games %3d (W %d, core lost %d), rounds total %5d median %s | by opponent %s | idle-cover (ammo >= 4, no shot on it that round) games %3d rounds %5d" % (
            t, len(S), len(P), sum(o["won"] for o in P), sum(o["lost_core"] for o in P), sum(o["phantom"] for o in P),
            med([o["phantom"] for o in P]), sorted(collections.Counter(o["opp"][:9] for o in P).items()), len(Id), sum(o["idle"] for o in Id)))
        if t in ("v11", "v11d"):
            for o in P:
                print("   %-9s %-8s %s core_lost %s phantom rounds %d idle rounds %d" % (o["opp"][:9], o["map"], "W" if o["won"] else "L", o["lost_core"], o["phantom"], o["idle"]))

    print("\n== E3 our spikes placed beside a live enemy spike (not on purpose in these versions)")
    for t in tags:
        S = [o for o in O if o["tag"] == t]
        Z = [z for o in S for z in o["duel"]]
        if not Z:
            continue
        for name, f in (("enemy spike not healed", lambda z: not z[2]), ("enemy spike healed", lambda z: z[2])):
            X = [z for z in Z if f(z)]
            if X:
                print("ALL %-4s pairs (our spike, adjacent enemy spike) %3d, %-22s %3d: enemy spike gone within 14 rounds %3d | of them our spike healed by us %d | n_e at placement %s | our spike's lifetime median %s" % (
                    t, len(Z), name, len(X), sum(1 for z in X if z[3]), sum(1 for z in X if z[1]),
                    sorted(collections.Counter(z[0] for z in X).items()), med([z[4] for z in X])))

    print("\n== E4 the ring: games with an enemy barrier on our ring")
    for t in tags:
        for op in opps:
            X = [o for o in O if o["tag"] == t and o["opp"] == op and o["bar_first"] is not None]
            if not X:
                continue
            print("%-4s %-22s games %2d of %2d (W %d) | first barrier r %s | max entrances held by the enemy %s (at r %s) | ring conveyors of ours that died to a spike %d" % (
                t, op[:22], len(X), sum(1 for o in O if o["tag"] == t and o["opp"] == op), sum(o["won"] for o in X),
                sorted(o["bar_first"] for o in X), [o["mx_ent"] for o in sorted(X, key=lambda o: o["bar_first"])],
                [o["mx_r"] for o in sorted(X, key=lambda o: o["bar_first"])], sum(o["ring_conv_spiked"] for o in X)))
    for t in tags:
        X = [o for o in O if o["tag"] == t and o["bar_first"] is not None]
        Y = [o for o in O if o["tag"] == t and o["bar_first"] is None]
        hi = [o for o in X if o["mx_ent"] >= 6]
        print("ALL %-4s ring-barrier games %3d W %3d | of them the enemy held >= 6 of our 8 entrances at once: %3d W %d | no ring barrier: %3d W %3d" % (
            t, len(X), sum(o["won"] for o in X), len(hi), sum(o["won"] for o in hi), len(Y), sum(o["won"] for o in Y)))


if __name__ == "__main__":
    main()
