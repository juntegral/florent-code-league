#!/usr/bin/env python3
"""Spawns that salvo.reserve's spawn rule (argument 5.2: spawn only if Ti - C >= need_ti + 26.4 while funded) would have
held back during GO/PLACE, on the argument's 254 games (combat maps).

  python3 -I experiments/2026-11-21-selection-2/review/check4.py > experiments/2026-11-21-selection-2/review/check4.txt

Definitions (fixed before the first run): a spawn = a "place" event of our builder_bot. Funded GO/PLACE = phase 1 or 2 and
stock >= 60 at the round before. C = floor(30 s) (builder cost 30 Ti, doc:958; s = plan.py scale). Held back = Ti - C <
need_ti + 26.4 at the round before (the 5.2 exception "home builders < 1" is not modelled: an upper bound). Home builders
during GO = our builders alive minus the squad size (plan.py squad bits)."""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import check  # noqa: E402

plan, rr, scene_server, decode = check.plan, check.rr, check.scene_server, check.decode


def one(g):
    if g["map"] in scene_server.SEALED or g["map"] in check.ECO:
        return None
    try:
        path = rr.open_game(g)
    except rr.Refused:
        return None
    us = g["us"]
    rows = plan.plan_rows(g)
    D = decode.decode(path)
    byr = {x["r"]: x for x in rows}
    n = held = 0
    for e in D["events"]:
        if not (e[1] == "place" and e[3] == us and e[4] == "builder_bot"):
            continue
        x = byr.get(e[0] - 1)
        if x is None or x["phase"] not in (1, 2) or x["stock"] < 60:
            continue
        n += 1
        if x["ti"] - math.floor(30 * x["scale"]) < x["need_ti"] + 26.4:
            held += 1
    home = [D["rounds"][x["r"]][us]["kinds"].get("builder_bot", 0) - x["squad"] for x in rows if x["phase"] == 1]
    return {"ver": g["version"], "won": g["won"], "opp": g["opponent"], "n": n, "held": held,
            "home_med": check.med(home) if home else None}


def main():
    import multiprocessing as mp
    old = check.argument_set()
    gs = [g for g in scene_server.games() if g["version"] == 5 or g.get("gid") in old]
    with mp.Pool(2) as pool:
        res = [o for o in pool.map(one, gs) if o is not None]
    for ver, name in ((9, "v10"), (5, "v4d")):
        for lab in ("won", "lost"):
            S = [o for o in res if o["ver"] == ver and o["won"] == (lab == "won")]
            print("  %s %-4s games %3d | spawns in funded GO/PLACE %3d, held back by the 5.2 rule %3d | games with such spawns %d"
                  " | home builders during GO, per-game median, median over games %s" % (
                      name, lab, len(S), sum(o["n"] for o in S), sum(o["held"] for o in S), sum(1 for o in S if o["n"]),
                      check.med([o["home_med"] for o in S if o["home_med"] is not None])))


if __name__ == "__main__":
    main()
