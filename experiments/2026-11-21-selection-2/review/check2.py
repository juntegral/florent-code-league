#!/usr/bin/env python3
"""Reviewer's second set of counts (the argument's 254 games only; see check.py for the game list and the holdout path).

  python3 -I experiments/2026-11-21-selection-2/review/check2.py > experiments/2026-11-21-selection-2/review/check2.txt

Definitions (fixed before the first run):
  G  upper bound of salvo.first + salvo.reserve together, static: from "ready" (GO, stock >= 140, someone arrived) titanium
     is counted as if we spent nothing: Ti_cf(r) = Ti(ready) + (titanium_collected(r) - titanium_collected(ready)) +
     2.5 (r - ready) [model: passive 10 per 4 rounds, doc:1326, assumed not inside titanium_collected], and the gate is frozen
     at need_ti(ready). PLACE_cf = the first round >= ready with someone arrived, stock >= 140, Ti_cf >= min(420, need(ready)).
     Rounds ready -> PLACE_cf (or the end). Compared with the argument's result-1 threshold (>= 10 rounds).
  H  the argument's 5.2 value rule applied to the Ti harvesters we placed while "funded" (stock >= 60, phase <= PLACE) on
     combat maps [model]: at the round before the placement, W = (need - Ti) / (2.5 + rate), rate = titanium_collected over
     the last 20 rounds / 20; m = Manhattan distance from the harvester to the nearest core tile - 1 (a stand-in for "the
     nearest entrance"); C = floor(20 s) + m floor(3 s) + 132 (0.05 + 0.01 m), s = scale (plan.py model).
     Allowed if Ti - C >= need, or C / 2.5 + (m + 1) < W.
  I  win condition of the games we won on combat maps, per opponent.
  J  binomial power of the S1 stop rule "5m + Leviathan: 9 wins or fewer in 14".
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import check  # noqa: E402  (same paths, game list and holdout path)

plan, rr, scene_server, decode = check.plan, check.rr, check.scene_server, check.decode
ECO = check.ECO


def one(g):
    if g["map"] in scene_server.SEALED or g["map"] in ECO:
        return None
    try:
        path = rr.open_game(g)
    except rr.Refused:
        return None
    us = g["us"]
    rows = plan.plan_rows(g)
    D = decode.decode(path, with_entities=True)
    o = {"gid": g["gid"] if "gid" in g else "%s_%s" % (g["match_id"], g["n"]), "opp": g["opponent"], "map": g["map"],
         "won": g["won"], "ver": g["version"], "wc": g.get("win_condition")}
    col = [row[us]["titanium_collected"] for row in D["rounds"]]
    T = D["header"]["rows"]
    # G
    go = next((x["r"] for x in rows if x["phase"] == 1), None)
    pl = next((x["r"] for x in rows if x["phase"] is not None and x["phase"] >= 2), None)
    if go is not None:
        end = pl if pl is not None else len(rows)
        seg = [x for x in rows[go:end] if x["phase"] == 1]
        rd = next((x for x in seg if x["stock"] >= 140 and x["arrived"] > 0), None)
        if rd is not None:
            r0 = rd["r"]
            gate = min(420, rd["need_ti"])
            cf = None
            for x in rows[r0:end]:
                ti = rd["ti"] + (col[x["r"]] - col[r0]) + 2.5 * (x["r"] - r0)
                if x["arrived"] > 0 and x["stock"] >= 140 and ti >= gate:
                    cf = x["r"]
                    break
            o["G"] = {"actual": end - r0, "cf": (cf - r0) if cf is not None else end - r0, "cf_found": cf is not None}
            # G2: the same bound with the freeze from the first funded round (stock >= 60 in PREP before this GO)
            f0 = next((x for x in rows[:go + 1] if x["phase"] is not None and x["phase"] == 0 and x["stock"] >= 60
                       and not any(y["phase"] is not None and y["phase"] >= 1 for y in rows[x["r"]:go])), None)
            if f0 is not None:
                gate2 = min(420, f0["need_ti"])
                cf2 = None
                for x in rows[r0:end]:
                    ti = f0["ti"] + (col[x["r"]] - col[f0["r"]]) + 2.5 * (x["r"] - f0["r"])
                    if x["arrived"] > 0 and x["stock"] >= 140 and ti >= gate2:
                        cf2 = x["r"]
                        break
                o["G"]["cf2"] = (cf2 - r0) if cf2 is not None else end - r0
                # G3: put back only what 5.2 filters (Ti harvesters, builder spawns; variant b also every conveyor) placed
                # in funded rounds from f0, at the cost and scale of the moment; their lost income is ignored (favours the
                # switch). PLACE_cf = the first round >= ready with someone arrived, stock >= 140 and
                # Ti + back >= min(420, need - scale_back).
                byr2 = {x["r"]: x for x in rows}
                ev = [e for e in D["events"] if e[1] == "place" and e[3] == us and f0["r"] <= e[0] < end
                      and byr2.get(e[0] - 1) is not None and byr2[e[0] - 1]["stock"] >= 60]
                for var in ("a", "b"):
                    cf3 = None
                    for x in rows[r0:end]:
                        back = dneed = 0.0
                        for e in ev:
                            if e[0] > x["r"]:
                                continue
                            sc = byr2[e[0] - 1]["scale"]
                            if e[4] == "harvester" and T[e[6]][e[5]] == "2":
                                back += math.floor(20 * sc)
                                dneed += 6.6
                            elif e[4] == "builder_bot":
                                back += math.floor(30 * sc)
                                dneed += 26.4
                            elif var == "b" and e[4] == "conveyor":
                                back += math.floor(3 * sc)
                                dneed += 1.32
                        if x["arrived"] > 0 and x["stock"] >= 140 and x["ti"] + back >= min(420, x["need_ti"] - dneed):
                            cf3 = x["r"]
                            break
                    o["G"]["cf3" + var] = (cf3 - r0) if cf3 is not None else end - r0
    # K: after FIRE in the games we won: rounds FIRE -> end, ammo dry-outs (ammo < 10 after having been >= 10), and our
    # Ti harvesters placed after FIRE
    fire = next((x["r"] for x in rows if x["phase"] == 3), None)
    if g["won"] and fire is not None:
        am = [row[us]["ammo"] for row in D["rounds"]]
        dry = sum(1 for r in range(fire + 1, len(am)) if am[r] < 10 <= am[r - 1])
        o["K"] = {"fire_to_end": len(rows) - 1 - fire, "dry": dry}
    # H
    core = next(c for c in D["header"]["cores"] if c["team"] == us)
    cx, cy = core["pos"]
    fp = [(cx + a, cy + b) for a in (0, 1) for b in (0, 1)]
    byr = {x["r"]: x for x in rows}
    h = {"n": 0, "allowed": 0, "rule1": 0}
    for e in D["events"]:
        if not (e[1] == "place" and e[3] == us and e[4] == "harvester"):
            continue
        x, y = e[5], e[6]
        try:
            if T[y][x] != "2":
                continue
        except Exception:
            continue
        x0 = byr.get(e[0] - 1)
        if x0 is None or x0["phase"] is None or x0["phase"] > 2 or x0["stock"] < 60:
            continue
        r = e[0] - 1
        rate = (col[r] - col[max(0, r - 20)]) / 20.0
        m = max(0, min(abs(x - a) + abs(y - b) for a, b in fp) - 1)
        s = x0["scale"]
        C = math.floor(20 * s) + m * math.floor(3 * s) + 132 * (0.05 + 0.01 * m)
        need, ti = x0["need_ti"], x0["ti"]
        h["n"] += 1
        if ti - C >= need:
            h["rule1"] += 1
            h["allowed"] += 1
        elif need > ti and C / 2.5 + (m + 1) < (need - ti) / (2.5 + rate):
            h["allowed"] += 1
    o["H"] = h
    return o


def binom_le(k, n, p):
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))


def main():
    import multiprocessing as mp
    old = check.argument_set()
    gs = [g for g in scene_server.games() if g["version"] == 5 or g.get("gid") in old]
    with mp.Pool(2) as pool:
        res = [o for o in pool.map(one, gs) if o is not None]
    print("combat games read %d (v10 %d, v4d %d)" % (len(res), sum(1 for o in res if o["ver"] == 9),
                                                     sum(1 for o in res if o["ver"] == 5)))
    print("\n== G  ready -> PLACE: actual vs the static upper bound of salvo.first + salvo.reserve (no Ti spent from ready on)")
    for ver, name in ((9, "v10"), (5, "v4d")):
        R = [o for o in res if o["ver"] == ver and "G" in o]
        for lab, S in (("won", [o for o in R if o["won"]]), ("lost", [o for o in R if not o["won"]]), ("all", R)):
            a10 = sum(1 for o in S if o["G"]["actual"] >= 10)
            c10 = sum(1 for o in S if o["G"]["cf"] >= 10)
            print("  %s %-4s ready games %3d | actual >= 10: %3d (%.3f) | bound >= 10: %3d (%.3f), bound found %d | "
                  "bound median %s" % (name, lab, len(S), a10, a10 / max(1, len(S)), c10, c10 / max(1, len(S)),
                                       sum(1 for o in S if o["G"]["cf_found"]), check.med([o["G"]["cf"] for o in S])))
        for op in sorted(set(o["opp"] for o in R)):
            S = [o for o in R if o["opp"] == op]
            print("     %-14s ready %2d | actual >= 10: %2d | bound >= 10: %2d | won %d" % (
                op[:14], len(S), sum(1 for o in S if o["G"]["actual"] >= 10), sum(1 for o in S if o["G"]["cf"] >= 10),
                sum(o["won"] for o in S)))
    print("\n== G2 the same bound with the freeze from the first funded PREP round before the GO (ready games, >= 10 rounds)")
    for ver, name in ((9, "v10"), (5, "v4d")):
        R = [o for o in res if o["ver"] == ver and "G" in o and "cf2" in o["G"]]
        for lab, S in (("won", [o for o in R if o["won"]]), ("lost", [o for o in R if not o["won"]]), ("all", R)):
            c10 = sum(1 for o in S if o["G"]["cf2"] >= 10)
            a10 = sum(1 for o in S if o["G"]["actual"] >= 10)
            print("  %s %-4s games %3d | actual >= 10: %3d | bound2 (freeze all) >= 10: %3d (%.3f) | G3a (harvesters+spawns put "
                  "back) >= 10: %3d (%.3f) | G3b (+conveyors) >= 10: %3d (%.3f)" % (
                      name, lab, len(S), a10, c10, c10 / max(1, len(S)),
                      sum(1 for o in S if o["G"]["cf3a"] >= 10), sum(1 for o in S if o["G"]["cf3a"] >= 10) / max(1, len(S)),
                      sum(1 for o in S if o["G"]["cf3b"] >= 10), sum(1 for o in S if o["G"]["cf3b"] >= 10) / max(1, len(S))))
    print("\n== K  our wins with a FIRE: rounds FIRE -> end, ammo dry-outs after FIRE (a dry-out means a re-burst was needed)")
    for ver, name in ((9, "v10"), (5, "v4d")):
        S = [o for o in res if o["ver"] == ver and "K" in o]
        print("  %s wins with FIRE %d | FIRE -> end median %s | games with >= 1 dry-out %d" % (
            name, len(S), check.med([o["K"]["fire_to_end"] for o in S]), sum(1 for o in S if o["K"]["dry"] >= 1)))
    print("\n== H  the 5.2 value rule on the Ti harvesters placed while funded [model]")
    for ver, name in ((9, "v10"), (5, "v4d")):
        for lab in ("won", "lost"):
            S = [o for o in res if o["ver"] == ver and o["won"] == (lab == "won")]
            n = sum(o["H"]["n"] for o in S)
            a = sum(o["H"]["allowed"] for o in S)
            r1 = sum(o["H"]["rule1"] for o in S)
            print("  %s %-4s games %3d | Ti harvesters placed while funded %3d | allowed by the rule %3d (Ti - C >= need: %d) "
                  "| blocked %3d" % (name, lab, len(S), n, a, r1, n - a))
    print("\n== I  win condition of our combat-map wins")
    for ver, name in ((9, "v10"), (5, "v4d")):
        for op in sorted(set(o["opp"] for o in res if o["ver"] == ver)):
            S = [o for o in res if o["ver"] == ver and o["opp"] == op and o["won"]]
            wc = {}
            for o in S:
                wc[o["wc"]] = wc.get(o["wc"], 0) + 1
            print("  %s %-14s wins %2d %s" % (name, op[:14], len(S), sorted(wc.items())))
    print("\n== J  S1 stop rule power: P(at most 9 wins of 14) for a true win rate p")
    for p in (0.85, 0.8, 0.75, 0.7, 0.65, 0.6, 0.5):
        print("  p %.2f: %.3f" % (p, binom_le(9, 14, p)))


if __name__ == "__main__":
    main()
