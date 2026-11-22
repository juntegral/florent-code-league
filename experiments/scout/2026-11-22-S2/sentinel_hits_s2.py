#!/usr/bin/env python3
"""Who took the HP of each sentinel in the S2 games: per sentinel, damage by enemy builder attacks on its tile, by enemy
spike strikes next to it (12 per strike, R-SPK-01/R-SPK-03), by enemy builder attacks (2 each, R-ATK-03), by enemy turret fire aimed at it;
a round's damage is split in that order (spike strikes first), the rest is "other".
Usage: python3 -I experiments/scout/2026-11-22-S2/sentinel_hits_s2.py"""
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import read_s2 as RS  # noqa: E402

for g in ("G1", "G2", "G3", "G4"):
    mid, n, mp_ = RS.GAMES[g]
    path = os.path.join(RS.REPLAYS, "%s_game_%d.replay26" % (mid, n))
    RS.render._refuse_holdout(path)
    nm = RS.names(mid)
    D = RS.decode.decode(path, with_entities=True)
    ev = {}
    for e in D["events"]:
        ev.setdefault(e[0], []).append(e)
    for lf in [x for x in D["lifetimes"] if x["kind"] == "sentinel"]:
        t, o, p = lf["team"], RS.other(lf["team"]), (lf["x"], lf["y"])
        by = {"builder_attack": 0, "spike": 0, "turret": 0, "other": 0}
        last = lf["died"] if lf["died"] is not None else len(D["rounds"]) - 1
        for r in range(lf["born"], last + 1):
            for e in ev.get(r, []):
                if e[1] == "damage" and e[2] == lf["id"]:
                    d = -e[7]
                    # one strike can be several fire rows (one per target tile): count spike tiles, not rows
                    ns = len(set((x[4], x[5]) for x in ev.get(r, []) if x[1] == "fire" and x[2] == o and x[3] == "spike"
                                 and max(abs(x[4] - p[0]), abs(x[5] - p[1])) <= 1))
                    na = sum(1 for x in ev.get(r, []) if x[1] == "attack" and x[3] == o and (x[6], x[7]) == p)
                    nt = sum(18 if x[3] == "sentinel" else 7 for x in ev.get(r, []) if x[1] == "fire" and x[2] == o
                             and x[3] in ("sentinel", "gunner") and (x[6], x[7]) == p)
                    sp = min(d, 12 * ns)
                    ba = min(d - sp, 2 * na)
                    tu = min(d - sp - ba, nt)
                    by["spike"] += sp
                    by["builder_attack"] += ba
                    by["turret"] += tu
                    by["other"] += d - sp - ba - tu
        print("%s %s sentinel r%d (%d,%d) died %s: damage by %s" % (g, nm[t], lf["born"], p[0], p[1], lf["died"], by))
