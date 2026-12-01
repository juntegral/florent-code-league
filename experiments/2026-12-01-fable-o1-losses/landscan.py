#!/usr/bin/env python3
"""Opponent builders' first arrivals on my half in the server games of one map since MINV (all opponents): per game the
first 3 thrown landings (round, tile) and the first 3 spike/sentinel/gunner builds within Chebyshev 4 of my core block,
with the builder's tile when it built.  python3 -I landscan.py REPLAYDIR MAP SEAT MINV [OPP...]"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode as D  # noqa: E402


def cb(C, x, y):
    return max(max(C[0] - x, 0, x - (C[0] + 1)), max(C[1] - y, 0, y - (C[1] + 1)))


def main():
    rep, mp, seat, minv = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
    opps = set(sys.argv[5:])
    rows = [json.loads(l) for l in open(os.path.join(ROOT, "ops", "scoreboard_rows.jsonl"))]
    seen = set()
    for r in rows:
        v = r.get("version") or r.get("ver") or 0
        if r.get("map") != mp or r.get("seat") != seat or v < minv or "match_id" not in r:
            continue
        if opps and r.get("opp") not in opps:
            continue
        k = (r["match_id"], r["game"])
        if k in seen:
            continue
        seen.add(k)
        p = os.path.join(rep, "%s_game_%d.replay26" % k)
        if not os.path.exists(p):
            continue
        d = D.decode(p, with_entities=True)
        us = seat
        th = "B" if us == "A" else "A"
        cores = {c["team"]: tuple(c["pos"]) for c in d["header"]["cores"]}
        C, E = cores[us], cores[th]
        lands = []
        pos = {}
        for l in d["lifetimes"]:
            if l["team"] != th or l["kind"] != "builder_bot":
                continue
            prev = (l["x"], l["y"])
            pos.setdefault(l["id"], {})[l["born"]] = prev
            for q in l.get("path", []):
                if abs(q[1] - prev[0]) + abs(q[2] - prev[1]) > 1 and \
                        abs(q[1] - C[0]) + abs(q[2] - C[1]) < abs(q[1] - E[0]) + abs(q[2] - E[1]):
                    lands.append((q[0], q[1], q[2], l["born"]))
                prev = (q[1], q[2])
        lands.sort()
        tur = []
        for e in d["events"]:
            if e[1] == "build_action" and e[3] == th and cb(C, e[6], e[7]) <= 4:
                tur.append((e[0], e[4], e[5], e[6], e[7]))
        kinds = {(e[0], e[5], e[6]): e[4] for e in d["events"] if e[1] == "place"}
        tur = [(t, bx, by, x, y, kinds.get((t, x, y))) for t, bx, by, x, y in tur
               if kinds.get((t, x, y)) in ("spike", "sentinel", "gunner")]
        print("%s v%d %s g%d %s %s r%d | lands %s | near-core turrets %s" % (
            r.get("opp"), v, r["match_id"][:8], r["game"], "W" if r["result"] == 1 else "L", r["cond"][:4], r["rounds"],
            " ".join("r%d(%d,%d)b%d" % x for x in lands[:3]),
            " ".join("r%d %s(%d,%d)@(%d,%d)" % (t, k[:2], x, y, bx, by) for t, bx, by, x, y, k in tur[:3])))


if __name__ == "__main__":
    main()
