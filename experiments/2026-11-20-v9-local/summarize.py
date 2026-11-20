#!/usr/bin/env python3
"""v9 local checks and the S3 split (predictions.md). Safety: L1 (health, a_health + every v9 game), L2 (off = v4d,
main.py = c_report.py). Behaviour (not a gate): graph arm vs graph-free arm, paired by (opponent, map, v9 seat, seed),
split by the S3 class of the same key measured on the off arm (s3cond.jsonl). Primary metric: our titanium collected at
r300 (the last round when the game ended earlier); second: win (1 / 0.5 / 0). Test: sign flips of the paired differences
(tools/replay/situations.signflip_p, exact up to 14 pairs), two-sided.
  python3 -I experiments/2026-11-20-v9-local/summarize.py > experiments/2026-11-20-v9-local/checks.txt"""
import json
import os
import statistics as stt
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import situations  # noqa: E402

V4D = "bots/v4d/c_report.py"
ARM = {"graph": "bots/v9/c_report.py", "local": "bots/v9/c_report_local.py", "off": "bots/v9/c_report_off.py"}


def rows(n):
    p = os.path.join(HERE, n + ".jsonl")
    return [json.loads(l) for l in open(p)] if os.path.exists(p) else []


R = {n: rows(n) for n in ("a_health", "b_off", "b_v4d", "b_main", "c_graph", "c_local", "c_off")}
for n, rs in R.items():
    for d in rs:
        if d["exit"] != 0 or d["res"] is None:
            print("EXIT %s %s" % (d["exit"], d["cmd"]))


def res(d):
    return {k: v for k, v in d["res"].items() if k != "replay"}


print("== L1 health: every v9 game (no tracebacks, no caught exceptions, no timed-out turns)")
n = bad = 0
mx = (0, None)
for name, rs in R.items():
    for d in rs:
        for t in "AB":
            bot = d["a"] if t == "A" else d["b"]
            if not bot.startswith("bots/v9/"):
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
                mx = (d["replay"]["max_exec_us"][t], "%s %s %s %s s%d" % (name, bot, d["map"], t, d["seed"]))
            if p:
                bad += 1
                print("  BAD %s %s %s seat %s s%d: %s" % (name, bot, d["map"], t, d["seed"], p))
print("  v9 seats checked %d, bad %d; largest turn time %d us (%s; 4 games in parallel)" % (n, bad, mx[0], mx[1]))

print("== L2 identity")
v4 = {}
for d in R["b_v4d"]:
    v4[d["map"]] = d
same = diff = 0
for d in R["b_off"]:
    e = v4.get(d["map"])
    ok = e is not None and res(d) == res(e)
    same += ok
    diff += not ok
    if not ok:
        print("  DIFFERENT off vs v4d", d["map"], d["a"], d["b"])
print("  main_off (= c_report_off) vs v4d against v4d: identical %d, different %d" % (same, diff))
mains = {}
for d in R["b_main"]:
    for t, me in (("A", d["a"]), ("B", d["b"])):
        if me.startswith("bots/v9/"):
            mains.setdefault((d["map"], t), {})[me] = res(d)
eq = sum(1 for v in mains.values() if len(v) == 2 and len(set(json.dumps(x, sort_keys=True) for x in v.values())) == 1)
print("  main.py vs c_report.py against v4d: identical result JSON in %d of %d" % (eq, len(mains)))

print("== behaviour: graph arm vs graph-free arm, paired, split by the S3 class (s3cond.jsonl, off arm)")


def key_and_value(d, bot):
    t = "A" if d["a"] == bot else "B"
    opp = d["b"] if t == "A" else d["a"]
    lw = t.lower()
    ca = d.get("replay", {}).get("collected_at", {}).get("300")
    ti = ca[t] if ca else d["res"][lw + "_titanium_collected"]
    w = d["res"]["winner"]
    win = 0.5 if w is None else (1.0 if w == t else 0.0)
    return (opp, d["map"], t, d["seed"]), ti, win, d["res"]["turns"]


V = {}
for arm in ("graph", "local", "off"):
    for d in R["c_" + arm]:
        k, ti, win, turns = key_and_value(d, ARM[arm])
        V.setdefault(k, {})[arm] = (ti, win, turns)
cls = {}
for l in open(os.path.join(HERE, "s3cond.jsonl")) if os.path.exists(os.path.join(HERE, "s3cond.jsonl")) else []:
    c = json.loads(l)
    cls[(c["opp"], c["map"], c["seat"], c["seed"])] = c
scores = {}
for group in ("both", "one", "neither", "none", "all"):
    ks = [k for k in V if "graph" in V[k] and "local" in V[k] and (group == "all" or cls.get(k, {}).get("class") == group)]
    dti = [V[k]["graph"][0] - V[k]["local"][0] for k in ks]
    dw = [V[k]["graph"][1] - V[k]["local"][1] for k in ks]
    if not ks:
        print("  %-8s pairs 0" % group)
        continue
    p = situations.signflip_p(dti)
    pw = situations.signflip_p(dw)
    scores[group] = (len(ks), stt.mean(dti), p, stt.mean(dw), pw)
    print("  %-8s pairs %3d | Ti@300 graph-local mean %+7.1f (graph better %d, worse %d, equal %d) p %.3g | win "
          "graph-local mean %+.3f p %.3g | wins graph %.1f local %.1f off %.1f" % (
              group, len(ks), stt.mean(dti), sum(1 for x in dti if x > 0), sum(1 for x in dti if x < 0),
              sum(1 for x in dti if x == 0), p, stt.mean(dw), pw, sum(V[k]["graph"][1] for k in ks),
              sum(V[k]["local"][1] for k in ks), sum(V[k]["off"][1] for k in ks if "off" in V[k])))
print("  by opponent and class (pairs: Ti@300 mean graph-local; wins graph/local/off):")
for opp in sorted(set(k[0] for k in V)):
    parts = []
    for group in ("both", "one", "neither", "none"):
        ks = [k for k in V if k[0] == opp and "graph" in V[k] and "local" in V[k] and cls.get(k, {}).get("class") == group]
        if ks:
            parts.append("%s %d: %+.0f; %.1f/%.1f/%.1f" % (
                group, len(ks), stt.mean(V[k]["graph"][0] - V[k]["local"][0] for k in ks),
                sum(V[k]["graph"][1] for k in ks), sum(V[k]["local"][1] for k in ks),
                sum(V[k]["off"][1] for k in ks if "off" in V[k])))
    print("    %-26s %s" % (opp.split("/")[-1], " | ".join(parts)))

print("== prediction scores")
print("  L1 -> %s (CPU alone: cpu_solo.txt)" % ("holds so far" if bad == 0 else "FALSIFIED"))
print("  L2 -> %s" % ("holds" if diff == 0 and same and eq == len(mains) and mains else "FALSIFIED"))


def verdict(group, want):
    if group not in scores:
        return "no pairs in this class: not scorable"
    n_, m, p, mw, pw = scores[group]
    if want == "graph_better":
        return "holds" if (m > 0 and p < 0.05) else "FALSIFIED (mean %+.1f, p %.3g, n %d)" % (m, p, n_)
    if want == "equal":
        return "holds" if p >= 0.05 else "FALSIFIED (mean %+.1f, p %.3g, n %d)" % (m, p, n_)
    return "holds" if not (m > 0 and p < 0.05) else "FALSIFIED: condition refuted (mean %+.1f, p %.3g, n %d)" % (m, p, n_)


print("  S3-1 (both: graph beats local) -> %s" % verdict("both", "graph_better"))
print("  S3-2 (neither: equal) -> %s" % verdict("neither", "equal"))
print("  S3-3 (one: graph not clearly better) -> %s" % verdict("one", "not_better"))
