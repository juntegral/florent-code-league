#!/usr/bin/env python3
"""The Ti gap vs one opponent on fano, per our seat, server games since v75 (ops/scoreboard_rows.jsonl + replays; match_info
never read): medians / ranges of Ti collected us / them (r30, r100, end), harvesters built by r30 / r100 (us, them), their
harvesters on our home ores, their spikes on our half by r60 and the round of the first, our harvesters killed by r150,
the stock at r30, and where our titanium went r31-end (spikes / harvesters / conveyors placed, heals, builder attacks).
  python3 -I agg.py REPLAYDIR OPP"""
import json
import os
import statistics as st
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode as D  # noqa: E402

rep, opp = sys.argv[1], sys.argv[2]
HOME = {"A": {(8, 1), (1, 8)}, "B": {(14, 7), (7, 14)}}
seen = set()
acc = defaultdict(lambda: defaultdict(list))
for l in open(os.path.join(ROOT, "ops", "scoreboard_rows.jsonl")):
    r = json.loads(l)
    if r.get("map") != "fano" or r.get("opp") != opp or (r.get("version") or 0) < 75 or "result" not in r:
        continue
    if r["gid"] in seen:
        continue
    seen.add(r["gid"])
    p = os.path.join(rep, r["gid"] + ".replay26")
    if not os.path.exists(p):
        continue
    us = r["seat"]
    th = "B" if us == "A" else "A"
    d = D.decode(p, with_entities=True)
    rs = d["rounds"]
    n = len(rs)
    cores = {c["team"]: tuple(c["pos"]) for c in d["header"]["cores"]}
    C, E = cores[us], cores[th]
    lt = d["lifetimes"]
    a = acc[us]
    a["W"].append(1 if r["result"] == 1 else 0)
    for q in (30, 100):
        a["ti%d_us" % q].append(rs[min(q, n - 1)][us]["titanium_collected"])
        a["ti%d_them" % q].append(rs[min(q, n - 1)][th]["titanium_collected"])
    a["tiend_us"].append(rs[-1][us]["titanium_collected"])
    a["tiend_them"].append(rs[-1][th]["titanium_collected"])
    a["stock30"].append(rs[min(30, n - 1)][us]["titanium"])
    hv = [x for x in lt if x["kind"] == "harvester"]
    for q in (30, 100):
        a["hv%d_us" % q].append(sum(1 for x in hv if x["team"] == us and x["born"] <= q))
        a["hv%d_them" % q].append(sum(1 for x in hv if x["team"] == th and x["born"] <= q))
    a["them_on_our_home"].append(sum(1 for x in hv if x["team"] == th and (x["x"], x["y"]) in HOME[us]))
    first_home = [x["born"] for x in hv if x["team"] == th and (x["x"], x["y"]) in HOME[us]]
    if first_home:
        a["them_home_first"].append(min(first_home))
    half = [x for x in lt if x["team"] == th and x["kind"] == "spike" and
            abs(x["x"] - C[0]) + abs(x["y"] - C[1]) < abs(x["x"] - E[0]) + abs(x["y"] - E[1])]
    a["sp60"].append(sum(1 for x in half if x["born"] <= 60))
    if half:
        a["sp_first"].append(min(x["born"] for x in half))
    a["our_hv_killed150"].append(sum(1 for x in hv if x["team"] == us and x["died"] is not None and x["died"] <= 150))
    ev = d["events"]
    pl = defaultdict(int)
    for e in ev:
        if e[1] == "place" and e[3] == us and e[0] > 30:
            pl[e[4]] += 1
    for k in ("spike", "harvester", "conveyor", "mine", "launcher"):
        a["after30_" + k].append(pl.get(k, 0))
    a["after30_heals"].append(sum(rs[q][us]["heals"] for q in range(31, n)))
    a["after30_attacks"].append(sum(rs[q][us]["attacks"] for q in range(31, n)))
    a["after30_passive"].append((n - 31) // 4 * 10)
for seat in sorted(acc):
    a = acc[seat]
    print("== %s fano seat %s: %d games, us W %d" % (opp, seat, len(a["W"]), sum(a["W"])))
    for k in sorted(a):
        if k == "W":
            continue
        v = a[k]
        print("  %-20s median %7.1f  range %d-%d  (n %d)" % (k, st.median(v), min(v), max(v), len(v)))
