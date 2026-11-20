#!/usr/bin/env python3
"""Post-hoc timetable (not a pre-registered gate): v4d vs v8 (lean on) against the unseeded starter, combat maps, both
seats, seed 1, over every run kept here: v4d = b_v4d_1, b_v4d_2, r_v4d_1..3 (5 runs); v8 = c_v8, r_v8_1..3 (4 runs).
Per map and seat: median GO, PLACE-GO, FIRE, first sentinel; and over all games the share with FIRE and the medians.
  python3 -I experiments/2026-11-20-v8-local/repeat_summary.py > experiments/2026-11-20-v8-local/repeat_summary.txt"""
import json
import os
import statistics as st

HERE = os.path.dirname(os.path.abspath(__file__))
SETS = {"v4d": ("bots/v4d/c_report.py", ["b_v4d_1", "b_v4d_2", "r_v4d_1", "r_v4d_2", "r_v4d_3"]),
        "v8": ("bots/v8/c_report.py", ["c_v8", "r_v8_1", "r_v8_2", "r_v8_3"])}
G = {}
for who, (bot, files) in SETS.items():
    for f in files:
        p = os.path.join(HERE, f + ".jsonl")
        if not os.path.exists(p):
            print("missing", f)
            continue
        for l in open(p):
            d = json.loads(l)
            if d["exit"] != 0 or d["res"] is None:
                print("EXIT %s %s" % (d["exit"], d["cmd"]))
                continue
            for t, me, o in (("A", d["a"], d["b"]), ("B", d["b"], d["a"])):
                if me == bot and o == "bots/starter":
                    sm = dict(d["lt"][t]["sm"])
                    sm["won"] = d["res"]["winner"] == t
                    sm["turns"] = d["res"]["turns"]
                    G.setdefault((d["map"], t), {}).setdefault(who, []).append(sm)


def med(xs):
    xs = [x for x in xs if x is not None]
    return ("%.0f" % st.median(xs)) if xs else "-"


def pg(s):
    return s["place"] - s["go"] if s.get("place") is not None and s.get("go") is not None else None


print("map/seat     | v4d n: GO  PLACE-GO  FIRE  1st-sent  won turns | v8 n: GO  PLACE-GO  FIRE  1st-sent  won turns")
for k in sorted(G):
    row = []
    for who in ("v4d", "v8"):
        ss = G[k].get(who, [])
        row.append("%d: %4s %5s %5s %5s %d/%d %4s" % (
            len(ss), med(s.get("go") for s in ss), med(pg(s) for s in ss), med(s.get("fire") for s in ss),
            med(s.get("first_sentinel") for s in ss), sum(s["won"] for s in ss), len(ss), med(s["turns"] for s in ss)))
    print("%-9s %s | %s | %s" % (k[0], k[1], row[0], row[1]))
for who in ("v4d", "v8"):
    ss = [s for k in G for s in G[k].get(who, [])]
    go = [s for s in ss if s.get("go") is not None]
    pl = [s for s in go if s.get("place") is not None]
    fi = [s for s in pl if s.get("fire") is not None]
    print("%-4s games %d GO %d PLACE %d FIRE %d | median PLACE-GO %s, GO->1st sentinel %s, FIRE %s, turns %s; won %d" % (
        who, len(ss), len(go), len(pl), len(fi), med(pg(s) for s in pl),
        med(s["first_sentinel"] - s["go"] for s in go if s.get("first_sentinel") is not None and s["first_sentinel"] >= s["go"]),
        med(s.get("fire") for s in fi), med(s["turns"] for s in ss), sum(s["won"] for s in ss)))
later = [(k, who) for k in G for who in ("v8",) if G[k].get("v8") and G[k].get("v4d")
         and st.median([s["fire"] if s.get("fire") is not None else 10 ** 4 for s in G[k]["v8"]])
         > st.median([s["fire"] if s.get("fire") is not None else 10 ** 4 for s in G[k]["v4d"]])]
print("map/seat where v8's median FIRE is later than v4d's (no FIRE counted as never): %s" % sorted(k for k, _ in later))
