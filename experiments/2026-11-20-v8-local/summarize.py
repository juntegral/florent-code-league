#!/usr/bin/env python3
"""v8 local checks (predictions.md L1-L5; no win-rate gate) from the checks.sh records in this folder. Only failed
commands get an `EXIT n` line. Our seat's strike timeline comes from strikemeter.py (store slot 0 phase; first sentinel
placed from the replay events)."""
import json
import os
import statistics as st

HERE = os.path.dirname(os.path.abspath(__file__))
V8 = "bots/v8/c_report.py"
OFF = "bots/v8/c_report_off.py"
V4D = "bots/v4d/c_report.py"
ST = "bots/starter"


def rows(n):
    p = os.path.join(HERE, n + ".jsonl")
    return [json.loads(l) for l in open(p)] if os.path.exists(p) else []


R = {n: rows(n) for n in ("a_v8", "b_off", "b_v4d_1", "b_v4d_2", "b_main", "b_eco_v8", "b_eco_v4d", "c_v8")}
for n, rs in R.items():
    for d in rs:
        if d["exit"] != 0 or d["res"] is None:
            print("EXIT %s %s" % (d["exit"], d["cmd"]))


def res(d):
    return {k: v for k, v in d["res"].items() if k != "replay"}


def mine(d, t):
    lw = t.lower()
    return {k: d["res"][k] for k in (lw + "_titanium_collected", lw + "_titanium", lw + "_units", lw + "_buildings")}


def games(name, bot):
    out = {}
    for d in R[name]:
        for t, me, o in (("A", d["a"], d["b"]), ("B", d["b"], d["a"])):
            if me == bot:
                out[("v4d" if o == V4D else o.split("/")[-1], d["map"], t, d["seed"])] = (d, t)
    return out


print("== (a) health: every v8 game (no tracebacks, no caught exceptions, no timed-out turns)")
n = bad = 0
mx = (0, None)
for name, rs in R.items():
    for d in rs:
        for t in "AB":
            bot = d["a"] if t == "A" else d["b"]
            if not bot.startswith("bots/v8/"):
                continue
            n += 1
            p = []
            if d["replay"]["stdout_errors"] or d.get("stderr_tb"):
                p.append("traceback")
            if d["report"][t]["caught_errors"]:
                p.append("caught %s" % d["report"][t]["last_errs"])
            if d["replay"]["tle_turns"][t]:
                p.append("tle %d" % d["replay"]["tle_turns"][t])
            if d["replay"]["max_exec_us"][t] > mx[0]:
                mx = (d["replay"]["max_exec_us"][t], "%s %s %s s%d" % (name, d["map"], t, d["seed"]))
            if p:
                bad += 1
                print("  BAD %s %s seat %s s%d: %s" % (name, d["map"], t, d["seed"], p))
print("  games checked %d, bad %d; largest turn time %d us (%s; 4 games in parallel)" % (n, bad, mx[0], mx[1]))

print("== (b) identity")
off = games("b_off", OFF)
v1 = games("b_v4d_1", V4D)
v2 = games("b_v4d_2", V4D)
same = diff = 0
for k, (d, t) in off.items():
    if k[0] != "v4d":
        continue
    e = v1.get(k)
    if e is None:
        e = v1.get(("v4d", k[1], "B" if k[2] == "A" else "A", k[3]))      # v4d vs v4d: one game covers both seats
    ok = e is not None and res(d) == res(e[0])
    same += ok
    diff += not ok
    if not ok:
        print("  DIFFERENT off vs v4d", k)
print("  main_off vs v4d (opponent v4d): identical %d, different %d" % (same, diff))
stable = [k for k in v1 if k[0] == "starter" and k in v2 and mine(*v1[k]) == mine(*v2[k])]
unstable = [k for k in v1 if k[0] == "starter" and k in v2 and mine(*v1[k]) != mine(*v2[k])]
s2 = sum(1 for k in stable if k in off and mine(*off[k]) == mine(*v1[k]))
print("  starter games: v4d's own numbers equal in two runs %d of %d (unstable: %s); main_off equal to v4d in %d of those %d" % (
    len(stable), len(stable) + len(unstable), sorted(unstable), s2, len(stable)))
mains = {}
for d in R["b_main"]:
    for t, me in (("A", d["a"]), ("B", d["b"])):
        if me.startswith("bots/v8/"):
            mains.setdefault((d["map"], t, d["seed"]), {})[me.split("/")[-1]] = (d["res"]["winner"] == t,
                                                                               d["res"][t.lower() + "_titanium_collected"],
                                                                               d["res"]["turns"])
eq = sum(1 for v in mains.values() if len(set(v.values())) == 1 and len(v) == 2)
print("  main.py vs c_report.py (opponent v4d): same (win, Ti collected, turns) in %d of %d" % (eq, len(mains)))
e8 = games("b_eco_v8", V8)
e4 = games("b_eco_v4d", V4D)
se = sum(1 for k in e8 if k in e4 and res(e8[k][0]) == res(e4[k][0]))
print("  economy maps v8 vs v4d (v3, v2 opponents): identical %d of %d" % (se, len(e8)))

print("== (c) timetable against starter, seed 1 (go / place / fire / first sentinel); v4d run 1 | run 2 | v8")
c8 = games("c_v8", V8)
L4bad = []
L4n = 0
fs4 = []
fs8 = []
for k in sorted(k for k in v1 if k[0] == "starter"):
    a = v1[k][0]["lt"][k[2]]["sm"]
    b = v2[k][0]["lt"][k[2]]["sm"] if k in v2 else {}
    c = c8[k][0]["lt"][k[2]]["sm"] if k in c8 else {}
    f = lambda s: "%4s/%4s/%4s/%4s" % (s.get("go"), s.get("place"), s.get("fire"), s.get("first_sentinel"))
    stab = "" if k in stable else "  (starter unstable)"
    print("  %-9s %s | %s | %s | %s%s" % (k[1], k[2], f(a), f(b), f(c), stab))
    if a.get("first_sentinel") is not None:
        fs4.append(a["first_sentinel"])
    if c.get("first_sentinel") is not None:
        fs8.append(c["first_sentinel"])
    if a.get("go") is not None and a.get("place") is not None and a["place"] - a["go"] == 61:
        L4n += 1
        if c.get("place") is None or c["place"] >= a["place"]:
            L4bad.append(("place", k[1], k[2]))
    if a.get("fire") is not None and (c.get("fire") is None or c["fire"] > a["fire"]):
        L4bad.append(("fire later", k[1], k[2]))
print("== prediction scores (L1-L5)")
print("  L1 health bad %d (above); CPU alone: cpu_solo.txt -> %s" % (bad, "holds so far" if bad == 0 else "FALSIFIED"))
print("  L2 off = v4d (opponent v4d): %d/%d; starter stable games %d/%d; main = c_report %d/%d -> %s" % (
    same, same + diff, s2, len(stable), eq, len(mains), "holds" if diff == 0 and s2 == len(stable) and eq == len(mains) else "FALSIFIED"))
print("  L3 economy maps identical %d/%d -> %s" % (se, len(e8), "holds" if se == len(e8) and e8 else "FALSIFIED"))
print("  L4 v4d games with PLACE-GO = 61: %d; violations %s -> %s" % (L4n, L4bad, "holds" if not L4bad else "FALSIFIED"))
print("  L5 median first sentinel v8 %s < v4d %s -> %s" % (
    st.median(fs8) if fs8 else None, st.median(fs4) if fs4 else None,
    "holds" if fs8 and fs4 and st.median(fs8) < st.median(fs4) else "FALSIFIED"))
