#!/usr/bin/env python3
"""Gate summary for v2 stage A from the rungames.py records in this folder (gate_*.jsonl). Prints one block per gate.
Only failed commands get an `EXIT n` line."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
V2 = "bots/v2/c_report.py"


def rows(name):
    return [json.loads(l) for l in open(os.path.join(HERE, name))]


def side(d, bot):
    return "A" if d["a"] == bot else "B"


def other(t):
    return "B" if t == "A" else "A"


allrows = []
for name in ("gate_a.jsonl", "gate_b.jsonl", "gate_c.jsonl", "gate_d.jsonl"):
    rs = rows(name)
    allrows += [(name, d) for d in rs]
    for d in rs:
        if d["exit"] != 0 or d["res"] is None:
            print("EXIT %s %s" % (d["exit"], d["cmd"]))


def health(d, t):
    res, rp, rep = d["res"], d["replay"], d["report"][t]
    lw = t.lower()
    probs = []
    if rp["stdout_errors"] or d.get("stderr_tb"):
        probs.append("traceback")
    if rep["caught_errors"]:
        probs.append("caught %d" % rep["caught_errors"])
    if rp["tle_turns"][t]:
        probs.append("tle %d" % rp["tle_turns"][t])
    if res[lw + "_titanium_collected"] < 1:
        probs.append("collected 0")
    if res[lw + "_buildings"] < 3:
        probs.append("buildings %d" % res[lw + "_buildings"])
    return probs


print("== gate (a) health: v2 on 10 maps, both seats, vs v1 (gate_d seed 1) and vs starter (gate_a)")
n = bad = 0
for name, d in allrows:
    if name not in ("gate_a.jsonl", "gate_d.jsonl") or (name == "gate_d.jsonl" and d["seed"] != 1):
        continue
    t = side(d, V2)
    p = health(d, t)
    n += 1
    if p:
        bad += 1
        print("  FAIL %s vs %s %s seat %s: %s" % (V2, d["b"] if t == "A" else d["a"], d["map"], t, p))
print("  games %d, failing %d" % (n, bad))

print("== gate (b) mines: v1 and v2 against experiments/2026-11-19-v2a-local/minebot.py")
for bot in ("bots/v1/c_report.py", V2):
    vict = found = laid = games = 0
    for name, d in allrows:
        if name != "gate_b.jsonl" or bot not in (d["a"], d["b"]):
            continue
        t = side(d, bot)
        games += 1
        vict += d["replay"]["mine_victims"][t]
        found += d["report"][t]["mines_found"]
        laid += d["replay"]["built"][other(t)].get("mine", 0)
    print("  %-22s games %d  enemy mines laid %d  my builders killed by mines %d  mines found (sum over my units) %d" % (
        bot, games, laid, vict, found))

print("== gate (c) economy maps vs bots/starter (titanium collected by v2)")
for mp, target in (("oresund", 25070), ("inari", 75180)):
    vals = []
    for name, d in allrows:
        if name == "gate_c.jsonl" and d["map"] == mp:
            t = side(d, V2)
            vals.append((d["seed"], t, d["res"][t.lower() + "_titanium_collected"]))
    print("  %-8s target %d: %s  min %d" % (mp, target, " ".join("s%d%s=%d" % v for v in vals), min(v[2] for v in vals)))

print("== gate (d) v2 vs v1, 10 maps, both seats, seeds 1 and 2")
w = l = 0
for name, d in allrows:
    if name != "gate_d.jsonl":
        continue
    t = side(d, V2)
    win = d["res"]["winner"] == t
    w += win
    l += not win
    print("  %-9s s%d seat %s %s  v2 %6d  v1 %6d  %s" % (d["map"], d["seed"], t, "WIN " if win else "LOSS",
          d["res"][t.lower() + "_titanium_collected"], d["res"][other(t).lower() + "_titanium_collected"],
          d["res"]["win_condition"]))
print("  v2 wins %d, losses %d" % (w, l))

print("== gate (e) CPU: max exec time of one v2 unit turn (replay exec_time_us), turns over 5 ms, timed-out turns")
mx = slow = tle = 0
where = None
for name, d in allrows:
    if V2 not in (d["a"], d["b"]):
        continue
    t = side(d, V2)
    rp = d["replay"]
    if rp["max_exec_us"][t] > mx:
        mx = rp["max_exec_us"][t]
        where = (d["map"], d["seed"], t, name)
    slow += rp["slow_turns_5ms"][t]
    tle += rp["tle_turns"][t]
print("  max %d us (%s), turns >= 5 ms: %d, timed out: %d, games %d" % (mx, where, slow, tle,
      sum(1 for _, d in allrows if V2 in (d["a"], d["b"]))))
