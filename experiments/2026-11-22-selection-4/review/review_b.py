#!/usr/bin/env python3
"""Independent review of docs/selection-argument-4.md, part 3: how often would n_floor(b) (5.1 1) let a small start
happen? b_true = enemy builders standing within Manhattan 4 of a heal tile of the enemy core at r2 (replay truth). The
bot's b is the count its squad sees at arrival, so b_seen <= b_true at the same round: a game with b_true = 0 has
n_floor = 2 for the bot too (a lower bound on small starts); b_true is read at r2, not at arrival (a proxy).
Games: the 67 at-risk won games and the 27 target games of review_calc.py, all of them band games that calc4.py already
read; every replay goes through rr.open_game (tools/replay/holdout.py + graphfeat.refuse_holdout) again; sealed maps are
refused here too. Two worker processes.

  python3 -I experiments/2026-11-22-selection-4/review/review_b.py > experiments/2026-11-22-selection-4/review/review_b.txt"""
import collections
import json
import multiprocessing as mp
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
S4 = os.path.dirname(HERE)
ROOT = os.path.abspath(os.path.join(S4, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-21-v11-server"))
import games_v11  # noqa: E402
import rr  # noqa: E402

SEALED = {"sognefjord", "aland", "andoya", "gotland", "varanger"}


def n_floor(b):
    m = min(8, b + 4)
    return next(n for n in range(1, 9) if 9 * n > 4 * m)


def one(job):
    g, r2, cls = job
    if g["map"] in SEALED:
        raise SystemExit("sealed map")
    try:
        path = rr.open_game(g)
    except rr.Refused as e:
        return {"gid": g["gid"], "refused": str(e)}
    s = rr.cached_series(g)
    them = "B" if g["us"] == "A" else "A"
    cx, cy = s["cores"][them]
    heal = [(cx, cy - 1), (cx + 1, cy - 1), (cx, cy + 2), (cx + 1, cy + 2), (cx - 1, cy), (cx - 1, cy + 1), (cx + 2, cy), (cx + 2, cy + 1)]
    D = rr.decode.decode(path, with_entities=True)
    b = on = 0
    for lf in D["lifetimes"]:
        if lf.get("kind") != "builder_bot" or lf.get("team") != them:
            continue
        born = lf.get("birth", lf.get("born"))
        died = lf.get("death", lf.get("died"))
        if born is None or born > r2 or (died is not None and died <= r2):
            continue
        x, y = lf.get("x"), lf.get("y")
        for (pr, px, py) in lf.get("path", []):
            if pr <= r2:
                x, y = px, py
        d = min(abs(x - hx) + abs(y - hy) for hx, hy in heal)
        b += d <= 4
        on += d == 0
    return {"gid": g["gid"], "cls": cls, "b": b, "on": on, "opp": g["opponent"]}


def main():
    rows = {json.loads(l)["gid"]: json.loads(l) for l in open(os.path.join(S4, "calc4_games.jsonl"))}
    jobs = []
    for g in games_v11.games():
        r = rows.get(g["gid"])
        if g["map"] == "oresund" or r is None or not r["r2"]:
            continue
        w2 = (r["place"] if r["place"] is not None else r["end"]) - r["r2"]["r"]
        if r["won"] and w2 >= 14:
            jobs.append((g, r["r2"]["r"], "at-risk won"))
        elif (not r["won"]) and r["place"] is None:
            jobs.append((g, r["r2"]["r"], "target"))
    with mp.Pool(2) as pool:
        out = pool.map(one, jobs, chunksize=2)
    ref = [o for o in out if "refused" in o]
    out = [o for o in out if "refused" not in o]
    print("jobs %d, refused %d, read %d" % (len(jobs), len(ref), len(out)))
    k0 = next(iter(out), None)
    for cls in ("at-risk won", "target"):
        X = [o for o in out if o["cls"] == cls]
        print("%-12s %3d | b_true at r2: %s | n_floor(b_true): %s | builders on a heal tile >= 1: %d" % (
            cls, len(X), dict(sorted(collections.Counter(min(o["b"], 9) for o in X).items())),
            dict(sorted(collections.Counter(n_floor(o["b"]) for o in X).items())), sum(1 for o in X if o["on"] >= 1)))
        for opp in sorted(set(o["opp"] for o in X)):
            Y = [o for o in X if o["opp"] == opp]
            print("      %-22s %3d | n_floor 2: %2d, 3: %2d, 4: %2d" % (opp, len(Y), sum(1 for o in Y if n_floor(o["b"]) == 2),
                  sum(1 for o in Y if n_floor(o["b"]) == 3), sum(1 for o in Y if n_floor(o["b"]) == 4)))
    with open(os.path.join(HERE, "review_b_games.jsonl"), "w") as fh:
        for o in out:
            fh.write(json.dumps(o, sort_keys=True) + "\n")
    print("\nEXIT lines: none")


if __name__ == "__main__":
    main()
