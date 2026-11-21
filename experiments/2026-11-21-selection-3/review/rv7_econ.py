#!/usr/bin/env python3
"""Review check 7 of docs/selection-argument-3.md (independent reviewer): in the core-siege games (an enemy sentinel shot
our core, S3/calc3c.py), was the game already decided by the economy when the siege began? Read from the series at the
first enemy sentinel shot on our core: our and the enemy's resources collected so far (series res = titanium + voltium
collected), connected harvesters (conn), whether our stock ever reached 140 (strike capacity) and our phase. For the games
where our core was kept: the win condition at the end (core_destroyed of the enemy core = we won by the strike; otherwise
the game went to the round limit). Same game lists and refusals as S3/calc3.py; combat maps.

  python3 -I experiments/2026-11-21-selection-3/review/rv7_econ.py > experiments/2026-11-21-selection-3/review/rv7_econ.txt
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


def one(g):
    if g["map"] in calc3.SEALED:
        raise SystemExit("sealed map")
    path = rr.open_game(g)
    s = rr.cached_series(g)
    R = s["rows"]
    us = g["us"]
    them = "B" if us == "A" else "A"
    core = tuple(s["cores"][us])
    ct = set((core[0] + a, core[1] + b) for a in (0, 1) for b in (0, 1))
    D = rr.decode.decode(path, with_entities=True)
    first = None
    for e in D["events"]:
        if e[1] == "fire" and e[2] == them and e[3] == "sentinel" and (e[6], e[7]) in ct:
            first = e[0]
            break
    if first is None:
        return None
    x = R[first]
    lost = (not g["won"]) and s["win_condition"] == "core_destroyed"
    s140 = next((r for r, o in enumerate(R) if o["stock"] >= 140), None)
    return {"tag": g["tag"], "opp": g["opponent"], "map": g["map"], "won": g["won"], "lost": lost, "wc": s["win_condition"],
            "first": first, "res_us": x["us"]["res"], "res_them": x["them"]["res"], "conn_us": x["us"]["conn"],
            "conn_them": x["them"]["conn"], "s140_before": s140 is not None and s140 <= first, "s140_ever": s140 is not None}


def main():
    G = [dict(g, tag=games_v11.NAME[g["version"]]) for g in games_v11.games()]
    G += [dict(g, tag="v11d") for g in dissect_games.games()]
    G = [g for g in G if g["map"] != calc3.ECO]
    with mp.Pool(2) as p:
        O = [o for o in p.map(one, G) if o]
    for t in ("v11", "v10", "v4d", "ALL"):
        S = [o for o in O if t == "ALL" or o["tag"] == t]
        for name, X in (("core lost", [o for o in S if o["lost"]]), ("core kept", [o for o in S if not o["lost"]])):
            if not X:
                continue
            ratio = [o["res_us"] / max(o["res_them"], 1) for o in X]
            print("%-4s %-9s games %3d (won %2d) | at the first core shot: our/enemy resources collected median %.2f, below 0.5 in %d | our conn median %s, enemy %s | stock 140 reached before it %d, ever %d | end conditions %s" % (
                t, name, len(X), sum(o["won"] for o in X), statistics.median(ratio), sum(1 for v in ratio if v < 0.5),
                statistics.median(o["conn_us"] for o in X), statistics.median(o["conn_them"] for o in X),
                sum(o["s140_before"] for o in X), sum(o["s140_ever"] for o in X),
                dict(collections.Counter((o["wc"], o["won"]) for o in X))))
    print("\nv11 core-siege games:")
    for o in sorted((o for o in O if o["tag"] == "v11"), key=lambda o: (o["opp"], o["map"])):
        print("  %-9s %-8s %s lost_core %-5s first r%-4d res us %5d them %5d conn us %2d them %2d | stock140 ever %s" % (
            o["opp"][:9], o["map"], "W" if o["won"] else "L", o["lost"], o["first"], o["res_us"], o["res_them"], o["conn_us"],
            o["conn_them"], o["s140_ever"]))


if __name__ == "__main__":
    main()
