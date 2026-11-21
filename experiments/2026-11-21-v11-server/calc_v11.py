#!/usr/bin/env python3
"""Section 8 readings recounted with the SAME detectors that set the pre-registered thresholds
(experiments/2026-11-21-homecut-selection/calc.py: reach(), sensed(), the game-level "half healed" scene, the cut-undone
share, the PRESSED/CUT departure outcome), on v11's server games (episodes_v11.jsonl, go_home_v11.jsonl; version 10) next to v10's band games (version 9,
experiments/2026-11-21-v10-server/episodes_v10.jsonl, go_home_v10.jsonl, ladder games left out) and the
version-5 numbers they were set on (experiments/2026-11-21-homecut-why/episodes.jsonl, go_home.jsonl). Game order =
games_v11.games() (match completed_at, game number). Opens no replay.
  python3 -I experiments/2026-11-21-v11-server/calc_v11.py"""
import json
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
WHY = os.path.join(ROOT, "experiments", "2026-11-21-homecut-why")
sys.path.insert(0, HERE)
import games_v11  # noqa: E402
V10S = os.path.join(ROOT, "experiments", "2026-11-21-v10-server")

WEAK4 = ("Pantheon", "Big O", "The Flotte Experience", "Lorem Ipsum")
HIT_DMG = 2
HP = {"conveyor": 20, "harvester": 30, "barrier": 30, "spike": 40, "builder": 40}


def reach(e):            # = calc.py:70-73
    k = max(1, e.get("max_per_round") or 1)
    return e["walk"] is not None and e["walk"] + 1 <= HP[e["kind"] if e["kind"] in HP else "conveyor"] // (k * HIT_DMG)


def sensed(e):           # = calc.py sensed()
    return bool(e.get("core_sees") or e.get("builder_sees_first"))


def rd(p):
    return [json.loads(l) for l in open(p) if l.strip()]


order = [g["gid"] for g in games_v11.games() if g["version"] == 10]
meta9 = {g["gid"]: g for g in games_v11.games() if g["version"] == 10}
band9 = set(g["gid"] for g in games_v11.games() if g["version"] == 9)
for name, eps, go, ordr in (("v11 (version 10, server)", rd(os.path.join(HERE, "episodes_v11.jsonl")),
                             rd(os.path.join(HERE, "go_home_v11.jsonl")), order),
                            ("v10 (version 9, band games: baseline only)",
                             [e for e in rd(os.path.join(V10S, "episodes_v10.jsonl")) if e["gid"] in band9],
                             [x for x in rd(os.path.join(V10S, "go_home_v10.jsonl")) if x["gid"] in band9], None),
                            ("v4d (version 5, selection games: baseline only)", rd(os.path.join(WHY, "episodes.jsonl")),
                             rd(os.path.join(WHY, "go_home.jsonl")), None)):
    print("=" * 110)
    print(name)
    for grp_name, grp in (("weak four", WEAK4), ("all six", None)):
        hit = [e for e in eps if e["type"] == "HIT" and (grp is None or e["opponent"] in grp)]
        byg = defaultdict(list)
        for e in hit:
            byg[e["gid"]].append(e)
        gs = []
        keys = ordr if ordr is not None else sorted(byg)
        for g in keys:
            v = byg.get(g, [])
            c = [e for e in v if reach(e) and (e.get("max_per_round") or 1) == 1 and sensed(e)]
            if c:
                gs.append((g, sum(1 for e in c if e["heals"] > 0), sum(1 for e in c if not e["killed"]), len(c)))
        half = [x for x in gs if x[1] * 2 >= x[3]]
        alive = [x for x in gs if x[2] * 2 >= x[3]]
        print("  [%s] line.heal: games with a reachable, sensed k=1 HIT episode %d; >= half healed %d (%.3f); >= half alive %d (%.3f)"
              % (grp_name, len(gs), len(half), len(half) / max(1, len(gs)), len(alive), len(alive) / max(1, len(gs))))
        if ordr is not None:
            six = gs[:6]
            nh = sum(1 for x in six if x[1] * 2 >= x[3])
            print("     first six (completion order): %s -> >= half healed in %d -> %s" % (
                [(meta9[g]["opponent"][:9], meta9[g]["map"], "%d/%d healed, %d alive" % (h, n, a)) for g, h, a, n in six], nh,
                "적중" if nh >= 4 else ("빗나감" if nh <= 1 else "판정 불가")))
        cg = defaultdict(list)
        for e in hit:
            if e["killed"] and e.get("loss") and (e["loss"].get("drop") or 0) > 0:
                cg[e["gid"]].append(e["loss"].get("restore") is not None)
        und = sum(1 for v in cg.values() if any(v))
        print("  [%s] line.rebuild 결과: games with a cutting HIT kill %d; with >= 1 cut undone before FIRE/end %d (%.3f)" % (
            grp_name, len(cg), und, und / max(1, len(cg))))
        if ordr is not None:
            six = [g for g in ordr if g in cg][:6]
            print("     first six: %s -> undone in %d" % ([(meta9[g]["opponent"][:9], meta9[g]["map"], any(cg[g])) for g in six],
                                                       sum(1 for g in six if any(cg[g]))))
        dep = [(x, x["deps"][0]) for x in go if x.get("deps") and (grp is None or x["opponent"] in grp)
               and x["deps"][0]["class"] != "INTACT"]
        low = sum(1 for x, d in dep if d["conn_d30"] < 0)
        print("  [%s] gate.reserve 결과: first departures PRESSED/CUT %d; conn lower 30 rounds later %d (%.3f); line kill in the next 30 rounds %d;"
              " PLACE %d, won %d" % (grp_name, len(dep), low, low / max(1, len(dep)), sum(1 for x, d in dep if d["kills_after30"] > 0),
                                     sum(1 for x, d in dep if d["place"]), sum(1 for x, d in dep if x["won"])))
        if ordr is not None:
            od = sorted(dep, key=lambda t: ordr.index(t[0]["gid"]))[:4]
            print("     first four: %s -> lower in %d" % ([(x["opponent"][:9], x["map"], d["class"], d["conn_d30"]) for x, d in od],
                                                      sum(1 for x, d in od if d["conn_d30"] < 0)))
