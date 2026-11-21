#!/usr/bin/env python3
"""Why no departure (or a late one) in the Big O games: per game, the PREP rounds (head phase 0) split by the analysis reason
of experiments/2026-11-21-v11-local/localplan.py plan_rows (volt<60 = stock below the departure gate; ti/cands = stock >= 60
and still home) and, for ti/cands, whether titanium already covered need_ti (model: plan.py scale) so that the forecast term
of bots/v11/strike.py PREP could not hold the squad (then only the candidate rule: gate.reserve(2)'s k < 1 under pressure, or
fewer than 2 candidates, or next_try). cls from the head (bits 27-28). Builders alive per round from lifetimes.
For v11 (version 10), v10 (version 9) and v4d (version 5) Big O band games. Opens replays through rr.open_game.
  python3 -I experiments/2026-11-21-v11-server/bigo_prep.py > bigo_prep.txt"""
import multiprocessing as mp
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import games_v11  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-21-v11-local"))
import rr  # noqa: E402
import localplan  # noqa: E402


def one(g):
    path = rr.open_game(g)
    us = g["us"]
    D = rr.decode.decode(path, with_entities=True)
    rows = localplan.plan_rows(path, us, D=D)
    st = localplan.plan.store(path, us)
    ours = [lf for lf in D["lifetimes"] if lf["team"] == us and lf["kind"] == "builder_bot"]
    c = {}
    first60 = None
    firstcover = None
    for r, x in enumerate(rows):
        if x["phase"] != 0:
            if x["phase"] is not None and x["phase"] >= 1:
                break
            continue
        head = st[r][0] if r < len(st) and st[r] else 0
        cls = (head >> 27) & 3
        if x["stock"] >= 60 and first60 is None:
            first60 = r
        k = x["why"]
        if k == "ti/cands":
            cov = x["ti"] >= x["need_ti"]
            k = "ti/cands, Ti>=need" if cov else "ti/cands, Ti<need"
            if cov and firstcover is None:
                firstcover = (r, cls, sum(1 for lf in ours if lf["born"] <= r and (lf["died"] is None or lf["died"] > r)))
        key = "%s cls%d" % (k, cls)
        c[key] = c.get(key, 0) + 1
    go = next((r for r, x in enumerate(rows) if x["phase"] is not None and x["phase"] >= 1), None)
    return {"g": g, "c": c, "first60": first60, "firstcover": firstcover, "go": go, "n": len(rows)}


def main():
    G = [g for g in games_v11.games() if g["opponent"] == "Big O" and g["map"] != "oresund"]
    with mp.Pool(2) as pool:
        res = pool.map(one, G, chunksize=1)
    res.sort(key=lambda x: (x["g"]["map"], -x["g"]["version"], x["g"]["completed_at"]))
    for x in res:
        g = x["g"]
        print("%-8s %s %s %s %s r%-4d GO %-5s first stock>=60 %-5s first PREP round with Ti>=need_ti (r, cls, builders) %-16s | %s" % (
            g["map"], games_v11.NAME[g["version"]], g["match_id"][:8], g["us"], "W" if g["won"] else "L", x["n"], x["go"],
            x["first60"], x["firstcover"], dict(sorted(x["c"].items()))))


if __name__ == "__main__":
    main()
