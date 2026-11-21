#!/usr/bin/env python3
"""Do opponents heal their core while our salvo fires? (the case where FIRE with few sentinels spends the stock without
outpacing the heals, bots/v10/strike.py:138-139). The argument's 254 games, combat maps, games with a FIRE.

  python3 -I experiments/2026-11-21-selection-2/review/check5.py > experiments/2026-11-21-selection-2/review/check5.txt

Definitions (fixed before the first run): FIRE = first round with phase 3. Their heals = "heal" events of their team whose
target is a tile of their core, from FIRE to the end. Our shots = "fire" events of our sentinels in the same span. Split by
whether every squad member had arrived at PLACE (the baseline cases where PLACE came with whoever arrived)."""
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
    them = "B" if us == "A" else "A"
    rows = plan.plan_rows(g)
    pl = next((x["r"] for x in rows if x["phase"] is not None and x["phase"] >= 2), None)
    fire = next((x["r"] for x in rows if x["phase"] == 3), None)
    if pl is None or fire is None:
        return None
    D = decode.decode(path)
    ec = next(c for c in D["header"]["cores"] if c["team"] == them)
    ex, ey = ec["pos"]
    efp = {(ex + a, ey + b) for a in (0, 1) for b in (0, 1)}
    heals = sum(1 for e in D["events"] if e[1] == "heal" and e[3] == them and e[0] >= fire and (e[6], e[7]) in efp)
    shots = sum(1 for e in D["events"] if e[1] == "fire" and e[2] == us and e[3] == "sentinel" and e[0] >= fire)
    a = rows[pl - 1]["arrived"], rows[pl - 1]["squad"]
    return {"ver": g["version"], "won": g["won"], "opp": g["opponent"], "heals": heals, "shots": shots, "all": a[0] >= a[1],
            "end": len(rows) - 1 - fire}


def main():
    import multiprocessing as mp
    old = check.argument_set()
    gs = [g for g in scene_server.games() if g["version"] == 5 or g.get("gid") in old]
    with mp.Pool(2) as pool:
        res = [o for o in pool.map(one, gs) if o is not None]
    print("  games with a FIRE %d" % len(res))
    for op in sorted(set(o["opp"] for o in res)) + ["ALL"]:
        S = [o for o in res if op == "ALL" or o["opp"] == op]
        print("  %-14s FIRE games %3d won %3d | games where they healed their core after our FIRE %3d | their core heals median "
              "%s | our sentinel shots after FIRE median %s | FIRE -> end median %s" % (
                  op[:14], len(S), sum(o["won"] for o in S), sum(1 for o in S if o["heals"]), check.med([o["heals"] for o in S]),
                  check.med([o["shots"] for o in S]), check.med([o["end"] for o in S])))
    for lab, S in (("all arrived", [o for o in res if o["all"]]), ("not all", [o for o in res if not o["all"]])):
        print("  %-12s games %3d won %3d | FIRE -> end median %s" % (lab, len(S), sum(o["won"] for o in S),
                                                                  check.med([o["end"] for o in S])))


if __name__ == "__main__":
    main()
