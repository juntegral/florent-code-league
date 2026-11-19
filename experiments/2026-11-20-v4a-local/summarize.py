#!/usr/bin/env python3
"""Gate summary for v4a from the rungames.py records in this folder. Only failed commands get an `EXIT n` line.
Identity: a v4a game and the v3 game with the same opponent, map, seat and seed must have the same result JSON
(winner, win condition, turns, titanium collected and stored, units, buildings)."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
V4 = "bots/v4a/c_report.py"
V3 = "bots/v3/c_report.py"


def rows(name):
    return [json.loads(l) for l in open(os.path.join(HERE, name))]


R = {n: rows(n + ".jsonl") for n in ("eco_v4a", "eco_v3", "id_v4a", "id_v3", "hs_v4a")}
for n, rs in R.items():
    for d in rs:
        if d["exit"] != 0 or d["res"] is None:
            print("EXIT %s %s" % (d["exit"], d["cmd"]))


def me(d, bot):
    return "A" if d["a"] == bot else "B"


def opp(d, bot):
    return d["b"] if d["a"] == bot else d["a"]


print("== economy maps: titanium collected (and harvesters at the end) by the bot under test")
for mp in ("oresund", "inari"):
    for name, bot in (("eco_v4a", V4), ("eco_v3", V3)):
        for o in ("bots/starter", V3):
            cells = []
            for d in R[name]:
                if d["map"] != mp or opp(d, bot) != o or (bot == V3 and o == V3):
                    continue
                t = me(d, bot)
                win = d["res"]["winner"] == t
                cells.append("s%d%s=%d%s" % (d["seed"], t, d["res"][t.lower() + "_titanium_collected"], "" if win else "(L)"))
            if cells:
                print("  %-8s %-6s vs %-20s %s" % (mp, bot.split("/")[1], o, " ".join(cells)))

print("== identity on the 8 combat maps (seed 1, both seats): v4a vs X compared with v3 vs X")
def key(d, bot):
    o = opp(d, bot)
    # v3 against itself is one game whichever seat is "mine": compare both v4a seats with it
    return (o, d["map"], "-" if o == V3 else me(d, bot), d["seed"])


v3 = {key(d, V3): d for d in R["id_v3"]}
same = diff = 0
for d in R["id_v4a"]:
    k = key(d, V4)
    e = v3.get(k)
    if e is None:
        print("  missing v3 game for", k)
        diff += 1
        continue
    a = dict(d["res"]); b = dict(e["res"])
    a.pop("replay", None); b.pop("replay", None)
    if a == b:
        same += 1
    else:
        diff += 1
        print("  DIFFERENT %s: v4a %s / v3 %s" % (k, a, b))
print("  identical %d, different %d" % (same, diff))

print("== health: every v4a game (no tracebacks, no caught exceptions, no timed-out turns)")
bad = n = 0
for name in ("eco_v4a", "id_v4a", "hs_v4a"):
    for d in R[name]:
        t = me(d, V4)
        n += 1
        p = []
        if d["replay"]["stdout_errors"] or d.get("stderr_tb"):
            p.append("traceback")
        if d["report"][t]["caught_errors"]:
            p.append("caught %d %s" % (d["report"][t]["caught_errors"], d["report"][t]["last_errs"]))
        if d["replay"]["tle_turns"][t]:
            p.append("tle %d" % d["replay"]["tle_turns"][t])
        if p:
            bad += 1
            print("  FAIL %s %s s%d seat %s: %s" % (opp(d, V4), d["map"], d["seed"], t, p))
print("  games %d, failing %d" % (n, bad))

print("== CPU: max exec time of one v4a unit turn (replay exec_time_us), turns >= 5 ms, timed out")
mx = slow = 0
where = None
for name in ("eco_v4a", "id_v4a", "hs_v4a"):
    for d in R[name]:
        t = me(d, V4)
        if d["replay"]["max_exec_us"][t] > mx:
            mx = d["replay"]["max_exec_us"][t]
            where = (d["map"], d["seed"], t, opp(d, V4))
        slow += d["replay"]["slow_turns_5ms"][t]
print("  max %d us at %s, turns >= 5 ms: %d" % (mx, where, slow))
