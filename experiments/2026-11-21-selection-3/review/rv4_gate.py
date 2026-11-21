#!/usr/bin/env python3
"""Review check 4 of docs/selection-argument-3.md (independent reviewer): could gate.recall (5.3) or its PREP condition
have acted in games we won? Replay stand-in for HomeState.volt_now <= 0 (bots/v11/homestate.py:255-258: voltium stacks on
entrance conveyors over the last FLOW_WINDOW = 4 rounds plus adjacent voltium harvesters): our voltium delivered to the
core did not grow over the last 4 rounds (series us.v_coll[r] - us.v_coll[r - 4] == 0, "dry4"). Stock = series stock
(ammo // 2 + voltium). D = bots/v11/strike.py travel(): Manhattan distance between the cores less rally_dist 7, at least
5 (true cores from the series, not the bot's guess). Same game lists and refusals as S3/calc3.py; combat maps.

  departures  rounds where our phase goes PREP (0) -> GO (1); "would be held" = stock < 140 and dry4 at that round
              (5.3 PREP condition: the bot would not have left that round).
  starve      in GO, consecutive rounds with stock < 140 and dry4 (5.3 'starve'); "would recall" = a run longer than 2D.
  aliasing    rounds with conn_v >= 1 (a voltium harvester connected) and dry4: how often the 4-round window reads 0
              although a line is connected.

  python3 -I experiments/2026-11-21-selection-3/review/rv4_gate.py > experiments/2026-11-21-selection-3/review/rv4_gate.txt
"""
import collections
import multiprocessing as mp
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import calc3  # noqa: E402
from calc3 import rr, games_v11, dissect_games  # noqa: E402


def one(g):
    if g["map"] in calc3.SEALED:
        raise SystemExit("sealed map")
    rr.open_game(g)
    s = rr.cached_series(g)
    R = s["rows"]
    N = len(R)
    us = g["us"]
    them = "B" if us == "A" else "A"
    a, b = s["cores"][us], s["cores"][them]
    Dm = max(5, abs(a[0] - b[0]) + abs(a[1] - b[1]) - 7)
    vc = [x["us"]["v_coll"] for x in R]
    dry = [r >= 4 and vc[r] - vc[r - 4] <= 0 for r in range(N)]
    ph = [x["phase"] for x in R]
    deps = []
    for r in range(1, N):
        if ph[r - 1] == 0 and ph[r] == 1:
            held = R[r]["stock"] < 140 and dry[r]
            wait = None
            if held:
                wait = next((q - r for q in range(r, N) if not dry[q] or R[q]["stock"] >= 140), None)
            deps.append({"r": r, "stock": R[r]["stock"], "held": held, "wait": wait})
    runs = []
    run = 0
    for r in range(N):
        if ph[r] == 1 and R[r]["stock"] < 140 and dry[r]:
            run += 1
        else:
            if run:
                runs.append((r - run, run))
            run = 0
    if run:
        runs.append((N - run, run))
    conn = sum(1 for r in range(N) if R[r]["us"]["conn_v"] >= 1)
    alias = sum(1 for r in range(N) if R[r]["us"]["conn_v"] >= 1 and dry[r])
    ms = rr.milestones(s)
    return {"tag": g["tag"], "opp": g["opponent"], "map": g["map"], "won": g["won"], "D": Dm, "deps": deps,
            "runs": runs, "conn": conn, "alias": alias, "fire": ms["fire"]}


def main():
    G = [dict(g, tag=games_v11.NAME[g["version"]]) for g in games_v11.games()]
    G += [dict(g, tag="v11d") for g in dissect_games.games()]
    G = [g for g in G if g["map"] != calc3.ECO]
    with mp.Pool(2) as p:
        O = p.map(one, G)
    for t in ("v11", "v10", "v4d", "ALL"):
        S = [o for o in O if t == "ALL" or o["tag"] == t]
        for name, X in (("won", [o for o in S if o["won"]]), ("lost", [o for o in S if not o["won"]])):
            deps = [d for o in X for d in o["deps"]]
            held = [d for d in deps if d["held"]]
            gh = sorted(set(id(o) for o in X for d in o["deps"] if d["held"]))
            rec = [o for o in X if any(n > 2 * o["D"] for r0, n in o["runs"])]
            recf = [o for o in rec if o["fire"] is not None]
            print("%-4s %-4s games %3d | departures %3d, would be held by the PREP condition %3d in %2d games (wait until inflow or stock 140: median %s) | games where gate.recall would fire (a starve run > 2D) %2d, of them games that reached FIRE %2d" % (
                t, name, len(X), len(deps), len(held), len(gh), sorted((d["wait"] if d["wait"] is not None else 9999) for d in held)[len(held) // 2] if held else None,
                len(rec), len(recf)))
        conn = sum(o["conn"] for o in S)
        alias = sum(o["alias"] for o in S)
        print("     aliasing: rounds with a voltium harvester connected %d, of them dry4 %d (%.1f%%)" % (conn, alias, 100.0 * alias / max(conn, 1)))
    print("\nwon games with a held departure or a recall-firing starve run:")
    for o in O:
        if not o["won"]:
            continue
        h = [d for d in o["deps"] if d["held"]]
        rc = [(r0, n) for r0, n in o["runs"] if n > 2 * o["D"]]
        if h or rc:
            print("  %-4s %-9s %-8s D %2d | held departures %s | starve runs > 2D %s | FIRE r%s" % (
                o["tag"], o["opp"][:9], o["map"], o["D"], [(d["r"], d["stock"], d["wait"]) for d in h], rc, o["fire"]))


if __name__ == "__main__":
    main()
