#!/usr/bin/env python3
"""Gate summary for v3 (stage B) from the rungames.py records in this folder (gate_*.jsonl). Only failed commands get an
`EXIT n` line."""
import json
import os
import statistics

HERE = os.path.dirname(os.path.abspath(__file__))
V3 = "bots/v3/c_report.py"
ECO = ("oresund", "inari")


def rows(name):
    return [json.loads(l) for l in open(os.path.join(HERE, name))]


def side(d, bot):
    return "A" if d["a"] == bot else "B"


def other(t):
    return "B" if t == "A" else "A"


R = {}
for name in ("gate_a", "gate_b", "gate_c", "gate_d"):
    R[name] = rows(name + ".jsonl")
    for d in R[name]:
        if d["exit"] != 0 or d["res"] is None:
            print("EXIT %s %s" % (d["exit"], d["cmd"]))


def health(d, t):
    rp, rep = d["replay"], d["report"][t]
    probs = []
    if rp["stdout_errors"] or d.get("stderr_tb"):
        probs.append("traceback")
    if rep["caught_errors"]:
        probs.append("caught %d %s" % (rep["caught_errors"], rep["last_errs"]))
    if rp["tle_turns"][t]:
        probs.append("tle %d" % rp["tle_turns"][t])
    return probs


print("== gate (a) health: v3 on 10 maps, both seats, vs bots/starter (gate_a) and vs v2 (gate_d)")
n = bad = 0
for name in ("gate_a", "gate_d"):
    for d in R[name]:
        t = side(d, V3)
        p = health(d, t)
        n += 1
        if p:
            bad += 1
            print("  FAIL vs %s %s s%d seat %s: %s" % (d["b"] if t == "A" else d["a"], d["map"], d["seed"], t, p))
print("  games %d, failing %d" % (n, bad))


def kills(rs, label):
    k = []
    lost = 0
    for d in rs:
        t = side(d, V3)
        res = d["res"]
        if res["win_condition"] == "core_destroyed":
            if res["winner"] == t:
                k.append(res["turns"])
            else:
                lost += 1
    games = len(rs)
    if k:
        print("  %-28s games %d  core_destroyed by v3 %d (median round %s, range %d-%d)  v3 core lost %d" % (
            label, games, len(k), statistics.median(k), min(k), max(k), lost))
    else:
        print("  %-28s games %d  core_destroyed by v3 0  v3 core lost %d" % (label, games, lost))


print("== gate (b) core-kill round on the 8 combat maps")
kills(R["gate_b"], "vs bench (do nothing)")
kills([d for d in R["gate_d"] if d["map"] not in ECO], "vs v2 (seeds 1-2)")
for d in R["gate_b"]:
    t = side(d, V3)
    print("    bench %-9s seat %s  %s round %d" % (d["map"], t, d["res"]["win_condition"], d["res"]["turns"]))

print("== gate (c) threat bots on the 8 combat maps, both seats (wins, v3 core HP min / at end)")
for bot in ("bots/_probe/early_sentinel.py", "bots/_probe/spike_mine.py"):
    w = 0
    hp = []
    for d in R["gate_c"]:
        if bot not in (d["a"], d["b"]):
            continue
        t = side(d, V3)
        win = d["res"]["winner"] == t
        w += win
        hm = d["replay_extra"]["core_hp_min"][t]
        hp.append(hm)
        print("    %-30s %-9s seat %s %s %s round %d  v3 core HP min %d" % (bot.split("/")[-1], d["map"], t,
              "WIN " if win else "LOSS", d["res"]["win_condition"], d["res"]["turns"], hm))
    print("  %-30s wins %d / %d, v3 core HP min: median %s, lowest %d" % (bot, w, len(hp), statistics.median(hp), min(hp)))

print("== gate (d) v3 vs v2, 10 maps, both seats, seeds 1-2")
w = l = 0
for d in R["gate_d"]:
    t = side(d, V3)
    win = d["res"]["winner"] == t
    w += win
    l += not win
    print("  %-9s s%d seat %s %s  %-19s round %4d  v3 %6d  v2 %6d" % (d["map"], d["seed"], t, "WIN " if win else "LOSS",
          d["res"]["win_condition"], d["res"]["turns"], d["res"][t.lower() + "_titanium_collected"],
          d["res"][other(t).lower() + "_titanium_collected"]))
print("  v3 wins %d, losses %d" % (w, l))

print("== gate (e) CPU: max exec time of one v3 unit turn (replay exec_time_us), turns over 5 ms, timed-out turns")
mx = slow = tle = 0
where = None
games = 0
for name, rs in R.items():
    for d in rs:
        t = side(d, V3)
        rp = d["replay"]
        games += 1
        if rp["max_exec_us"][t] > mx:
            mx = rp["max_exec_us"][t]
            where = (d["map"], d["seed"], t, name)
        slow += rp["slow_turns_5ms"][t]
        tle += rp["tle_turns"][t]
print("  max %d us (%s), turns >= 5 ms: %d, timed out: %d, games %d" % (mx, where, slow, tle, games))
