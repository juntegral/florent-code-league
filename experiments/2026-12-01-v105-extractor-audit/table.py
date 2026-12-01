#!/usr/bin/env python3
"""v105 table (docs/build-v105-extractor-audit-2026-12-01.md): per race_sched* seat the audit (res/audit.jsonl) and, for
the seats that play (race_sched.py's merge order, mapcfg race.sched), our tuple against an idle bot (res/play_ours.jsonl)
beside the source team's server tuple, at the r1000 end for a full order and at the cap round for a capped opening.
  python3 -I table.py res/audit.jsonl res/play_ours.jsonl"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "bots", "v15"))
from mapcfg import MAPCFG  # noqa: E402

# race_sched.py: SCHEDS = dict(data, **v66, **v70, **v78), then update v80, v82, v83, v84, v90, v92, v93, v100t (a
# later table replaces the whole map)
MERGE = ["race_sched_data", "race_sched_v66", "race_sched_v70", "race_sched_v78", "race_sched_v80", "race_sched_v82",
         "race_sched_v83", "race_sched_v84", "race_sched_v90", "race_sched_v92", "race_sched_v93", "race_sched_v100t",
         "race_sched_v100u"]
SEAT = {"varanger": {(2, 2): "A", (32, 32): "B"}, "inari": {(2, 11): "A", (40, 11): "B"},
        "oresund": {(3, 9): "A", (25, 9): "B"}, "gotland": {(2, 2): "A", (32, 32): "B"},
        "aland": {(3, 3): "A", (27, 27): "B"}, "hallands": {(1, 1): "A", (28, 28): "B"},
        "sognefjord": {(2, 11): "A", (32, 11): "B"}, "tjorn": {(3, 13): "A", (17, 13): "B"},
        "dovre": {(2, 2): "A", (27, 27): "B"}}


def main():
    rows = [json.loads(l) for l in open(sys.argv[1])]
    plays = {(p["map"], p["seat"]): p for p in (json.loads(l) for l in open(sys.argv[2]))}
    live = {}
    for r in rows:
        if r["map"] in MAPCFG and MAPCFG[r["map"]].get("race.sched"):
            if r["mod"] in MERGE:
                cur = live.get(r["map"])
                if cur is None or MERGE.index(r["mod"]) >= MERGE.index(cur):
                    live[r["map"]] = r["mod"]
    print("| table | map | seat | src (replay, team, carried) | horizon | missing b/d | missing steps (inner / tail) | extra | "
          "order | deaths differ | playing | ours vs idle | source server | ours below? |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for r in rows:
        c = tuple(r["core"])
        seat = SEAT.get(r["map"], {}).get(c, "?")
        on = live.get(r["map"]) == r["mod"]
        if "status" in r:
            src = "%s (%s)" % (r["src"][:28], r["status"])
            print("| %s | %s | %s | %s | | | | | | | %s | | | |" % (r["mod"][11:] or "data", r["map"], seat, src,
                                                                  "yes" if on else ""))
            continue
        hz = "r1000" if r["full"] else "r%d" % r["hz"]
        ours = theirs = below = ""
        if on and (r["map"], seat) in plays:
            p = plays[(r["map"], seat)]
            if r["full"]:
                o, t = p["res"], r["server"]
            else:
                o, t = p["at"].get(str(r["hz"])), r["server_at"].get(str(r["hz"]))
            ours, theirs = "%s" % (o,), "%s" % (t,)
            below = "yes" if o and t and o < t else "no"
            if p["tb"] or any(p["tle"].values()):
                ours += " tb%d tle%s" % (p["tb"], p["tle"])
        print("| %s | %s | %s | %s %s %s | %s | %d | %d / %d | %d | %d | %s | %s | %s | %s | %s |" % (
            r["mod"][11:] or "data", r["map"], seat, r["replay"][:13], r["team"], r["tr"], hz, r["miss_bd"], r["miss_m"],
            r["miss_m_tail"], r["extra"], r["order"], len(r["deaths"]), "yes" if on else "", ours, theirs, below))


if __name__ == "__main__":
    main()
