#!/usr/bin/env python3
"""Baseline of the salvo.first falsifier "we lost a sentinel of ours after PLACE and before FIRE" (argument 7, 2nd column),
on the argument's 254 games (combat maps, games with a PLACE). Also our sentinels standing at FIRE.

  python3 -I experiments/2026-11-21-selection-2/review/check3.py > experiments/2026-11-21-selection-2/review/check3.txt

Definitions (fixed before the first run): PLACE = first round with phase >= 2, FIRE = first round with phase 3 (or the end);
a loss = a "remove" event of one of our sentinels with PLACE <= round < FIRE. Standing at FIRE = our sentinels alive then."""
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
    pl = next((x["r"] for x in rows if x["phase"] is not None and x["phase"] >= 2), None)
    if pl is None:
        return None
    fire = next((x["r"] for x in rows if x["phase"] == 3), len(rows) - 1)
    D = decode.decode(path, with_entities=True)
    lost = sum(1 for e in D["events"] if e[1] == "remove" and e[3] == us and e[4] == "sentinel" and pl <= e[0] < fire)
    stand = sum(1 for lf in D["lifetimes"] if lf["team"] == us and lf["kind"] == "sentinel" and lf["born"] <= fire
                and (lf["died"] is None or lf["died"] > fire))
    arr = rows[pl - 1]["arrived"], rows[pl - 1]["squad"]
    return {"ver": g["version"], "won": g["won"], "opp": g["opponent"], "lost": lost, "stand": stand, "all_arr": arr[0] >= arr[1],
            "p2f": fire - pl}


def main():
    import multiprocessing as mp
    old = check.argument_set()
    gs = [g for g in scene_server.games() if g["version"] == 5 or g.get("gid") in old]
    with mp.Pool(2) as pool:
        res = [o for o in pool.map(one, gs) if o is not None]
    for ver, name in ((9, "v10"), (5, "v4d")):
        R = [o for o in res if o["ver"] == ver]
        for lab, S in (("won", [o for o in R if o["won"]]), ("lost", [o for o in R if not o["won"]]), ("all", R)):
            n = len(S)
            k = sum(1 for o in S if o["lost"] >= 1)
            print("  %s %-4s PLACE games %3d | lost a sentinel between PLACE and FIRE: %3d (%.3f) | PLACE->FIRE median %s | "
                  "standing at FIRE median %s | PLACE with all arrived %d; of those lost a sentinel %d; of the others %d" % (
                      name, lab, n, k, k / max(1, n), check.med([o["p2f"] for o in S]), check.med([o["stand"] for o in S]),
                      sum(o["all_arr"] for o in S), sum(1 for o in S if o["all_arr"] and o["lost"]),
                      sum(1 for o in S if not o["all_arr"] and o["lost"])))
    print("  standing at FIRE by arrival at PLACE (all versions, combat PLACE games):")
    for lab, S in (("all arrived", [o for o in res if o["all_arr"]]), ("not all", [o for o in res if not o["all_arr"]])):
        st = sorted(o["stand"] for o in S)
        print("    %-12s games %3d | standing at FIRE median %s, distribution %s | won %d | PLACE->FIRE <= 8 (built >= 4 "
              "before the cap) in %d" % (lab, len(S), check.med(st), {k: st.count(k) for k in sorted(set(st))},
                                          sum(o["won"] for o in S), sum(1 for o in S if o["p2f"] <= 8)))
    import math
    R = [o for o in res]
    p = sum(1 for o in R if o["lost"] >= 1) / len(R)
    tail = sum(math.comb(6, i) * p ** i * (1 - p) ** (6 - i) for i in range(3, 7))
    print("  pooled rate %.3f -> P(at least 3 of six) if nothing changes: %.3f" % (p, tail))


if __name__ == "__main__":
    main()
