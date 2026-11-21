#!/usr/bin/env python3
"""Review check 1 of docs/selection-argument-3.md (independent first-round reviewer): does the fast/slow split of the
core-siege games (S3/calc3c.py: span from the first enemy sentinel shot on our core to the end <= 20 rounds) describe how
the core was lost, and is the kept-vs-lost removal comparison (P7) time-matched? Same game lists and refusals as
S3/calc3c.py (rr.open_game, sealed maps refused, oresund dropped). Written by the reviewer; it does not change any
definition of the argument, it adds new ones:

  dmg share     over [first core shot, end] of a core-lost game: enemy hits on our core tiles by source, from the fire
                and attack events (sentinel 18, gunner 7, builder attack 2: doc:1090, doc:1080, doc:1016) and our heals
                on the core (+4 each, R-HEAL-01).
  onset         first round at which the number of distinct enemy sentinels that shot our core within the last 4 rounds
                reaches its game maximum ("peak"), and the rounds from that onset to the end.
  hp250         first round our core HP (series row us.core) is <= 250, and rounds from it to the end.
  arrivals      distinct shooters and their first-core-shot rounds; shooters that started after the first one.
  matched       per shooter, removed within W = 30 rounds of its own first core shot, counted only for shooters with at
                least W rounds of game left (or removed earlier), split by core lost / core kept.

  python3 -I experiments/2026-11-21-selection-3/review/rv1_siege.py > experiments/2026-11-21-selection-3/review/rv1_siege.txt
"""
import collections
import multiprocessing as mp
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import calc3  # noqa: E402
from calc3 import rr, games_v11, dissect_games  # noqa: E402

W = 30


def med(v):
    v = [x for x in v if x is not None]
    return statistics.median(v) if v else None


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
    ct = set((core[0] + a, core[1] + b) for a in (0, 1) for b in (0, 1))
    D = rr.decode.decode(path, with_entities=True)
    ev = collections.defaultdict(list)
    for e in D["events"]:
        ev[e[0]].append(e)
    tile = {}
    sh = {}
    first = None
    hits = collections.Counter()
    heals = 0
    act = collections.defaultdict(set)    # round -> shooter ids firing on the core
    for r in range(N):
        for e in ev.get(r, []):
            k = e[1]
            if k == "place":
                _, _, bid, t, kind, x, y, h = e
                if kind not in ("builder_bot", "core"):
                    tile[(x, y)] = (bid, kind, t)
            elif k == "remove":
                _, _, bid, t, kind, x, y = e
                if tile.get((x, y), (None,))[0] == bid:
                    del tile[(x, y)]
                if bid in sh and sh[bid]["gone"] is None:
                    sh[bid]["gone"] = r
            elif k == "fire" and e[2] == them and (e[6], e[7]) in ct:
                if e[3] == "sentinel":
                    b = tile.get((e[4], e[5]))
                    if b is None:
                        continue
                    if b[0] not in sh:
                        sh[b[0]] = {"f0": r, "gone": None}
                    act[r].add(b[0])
                    first = r if first is None else first
                if first is not None:
                    hits[e[3]] += 1
            elif k == "attack" and e[3] == them and (e[6], e[7]) in ct and first is not None:
                hits["builder"] += 1
            elif k == "heal" and e[3] == us and (e[6], e[7]) in ct and first is not None:
                heals += 1
    if first is None:
        return None
    lost = (not g["won"]) and s["win_condition"] == "core_destroyed"
    end = N - 1
    active = {}
    for r in range(first, N):
        ids = set()
        for q in range(r - 3, r + 1):
            ids |= act.get(q, set())
        active[r] = len(ids)
    peak = max(active.values())
    onset = min(r for r, v in active.items() if v == peak)
    hp250 = next((r for r in range(first, N) if R[r]["us"]["core"] <= 250), None)
    dmg = {"sentinel": 18 * hits["sentinel"], "gunner": 7 * hits["gunner"], "builder": 2 * hits["builder"]}
    other = sum(v for k, v in hits.items() if k not in ("sentinel", "gunner", "builder"))
    f0s = sorted(v["f0"] for v in sh.values())
    matched = []
    for v in sh.values():
        if v["gone"] is not None and v["gone"] - v["f0"] <= W:
            matched.append(True)
        elif end - v["f0"] >= W:
            matched.append(False)
    return {"tag": g["tag"], "opp": g["opponent"], "map": g["map"], "won": g["won"], "lost": lost, "first": first,
            "end": end, "span": end - first, "peak": peak, "onset": onset, "to_end": end - onset, "hp250": hp250,
            "dmg": dmg, "other_hits": other, "heals": heals, "f0s": f0s, "matched": matched}


def main():
    G = [dict(g, tag=games_v11.NAME[g["version"]]) for g in games_v11.games()]
    G += [dict(g, tag="v11d") for g in dissect_games.games()]
    G = [g for g in G if g["map"] != calc3.ECO]
    with mp.Pool(2) as p:
        O = [o for o in p.map(one, G) if o]
    print("siege games %d (reviewer recount; S3/calc3c.txt:1 says 107)" % len(O))
    for tag in ("v11", "v10", "v4d", "ALL"):
        S = [o for o in O if tag == "ALL" or o["tag"] == tag]
        L = [o for o in S if o["lost"]]
        slow = [o for o in L if o["span"] > 20]
        fast = [o for o in L if o["span"] <= 20]
        print("\n== %s: core-lost %d (span <= 20: %d, span > 20 'slow': %d)" % (tag, len(L), len(fast), len(slow)))
        for name, X in (("slow", slow), ("fast", fast)):
            if not X:
                continue
            sd = sum(o["dmg"]["sentinel"] for o in X)
            gd = sum(o["dmg"]["gunner"] for o in X)
            bd = sum(o["dmg"]["builder"] for o in X)
            tot = sd + gd + bd
            print("  %s: damage on our core after the first sentinel shot: sentinel %d (%.0f%%), gunner %d, builder %d, other-kind hits %d | our core heals x4 = %d" % (
                name, sd, 100.0 * sd / max(tot, 1), gd, bd, sum(o["other_hits"] for o in X), 4 * sum(o["heals"] for o in X)))
            print("        span median %s | peak simultaneous shooters (4-round window) median %s | onset of the peak -> end median %s, <= 20 in %d of %d | core HP <= 250 -> end median %s, <= 20 in %d of %d" % (
                med([o["span"] for o in X]), med([o["peak"] for o in X]), med([o["to_end"] for o in X]),
                sum(1 for o in X if o["to_end"] <= 20), len(X), med([o["end"] - o["hp250"] for o in X if o["hp250"] is not None]),
                sum(1 for o in X if o["hp250"] is not None and o["end"] - o["hp250"] <= 20), sum(1 for o in X if o["hp250"] is not None)))
            print("        shooters per game median %s, shooters that began after the first one: %d of %d" % (
                med([len(o["f0s"]) for o in X]), sum(len(o["f0s"]) - 1 for o in X), sum(len(o["f0s"]) for o in X)))
        kept = [o for o in S if not o["lost"]]
        for name, X in (("core lost", L), ("core kept", kept)):
            m = [x for o in X for x in o["matched"]]
            print("  matched removal (removed within %d rounds of its own first core shot, shooters with >= %d rounds left): %s %d of %d (%.2f)" % (
                W, W, name, sum(m), len(m), sum(m) / max(len(m), 1)))
        if tag == "v11":
            for o in sorted(slow, key=lambda o: (o["opp"], o["map"])):
                print("   %-9s %-8s span %3d peak %d onset->end %3d hp250->end %s sentinel dmg %4d gunner %3d builder %3d heals %4d | shooter starts %s" % (
                    o["opp"][:9], o["map"], o["span"], o["peak"], o["to_end"], None if o["hp250"] is None else o["end"] - o["hp250"],
                    o["dmg"]["sentinel"], o["dmg"]["gunner"], o["dmg"]["builder"], o["heals"], o["f0s"]))


if __name__ == "__main__":
    main()
