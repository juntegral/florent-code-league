#!/usr/bin/env python3
"""Gate summary for v5 from the rungames.py records in this folder. Only failed commands get an `EXIT n` line.
Per game and seat of the bot under test (tools/replay/losstag.py metrics, recorded by rungames.py):
  win; Ti share = our titanium collected / (ours + theirs) at the end; builders lost to spikes (losstag cause "spike");
  our spikes built (replay); enemy buildings killed by our spikes (harvesters, conveyors, others); strike: departed
  (store phase >= GO; median round), fired (phase FIRE reached or the enemy core hit)."""
import json
import os
import statistics as st

HERE = os.path.dirname(os.path.abspath(__file__))
V5 = "bots/v5/c_report.py"
V3 = "bots/v3/c_report.py"
V4B = "bots/v4b/c_report.py"
ALONE = ["narrow", "homeclear", "forward", "off"]


def rows(name):
    p = os.path.join(HERE, name + ".jsonl")
    return [json.loads(l) for l in open(p)] if os.path.exists(p) else []


R = {n: rows(n) for n in ["b_v5", "b_v3", "a_v5", "d_v5", "d_v4b"] + ["c_" + k for k in ALONE]}
for n, rs in R.items():
    for d in rs:
        if d["exit"] != 0 or d["res"] is None:
            print("EXIT %s %s" % (d["exit"], d["cmd"]))


def short(b):
    return b.split("/")[-1].replace(".py", "") if "_probe" in b else b.split("/")[1]


def games(name, bot):
    out = {}
    for d in R[name]:
        for t, me, o in (("A", d["a"], d["b"]), ("B", d["b"], d["a"])):
            if me == bot:
                out[(short(o) if o != bot else "v3", d["map"], t, d["seed"])] = (d, t)
    return out


def cell(d, t):
    lt = d["lt"][t]
    s = lt["strike"] or {}
    tot = lt["ti_us"] + lt["ti_them"]
    k = lt["killed_by_our_spikes"]
    return {"win": d["res"]["winner"] == t, "share": lt["ti_us"] / tot if tot else 0.5,
            "spk_lost": lt["builders_lost"].get("spike", 0), "spikes": d["replay"]["built"][t].get("spike", 0),
            "killed": k["harvester"] + k["conveyor"] + k["other"], "go": s.get("go"),
            "fired": s.get("fire") is not None or lt["enemy_core_first_hit"] is not None}


def fmt(cs):
    if not cs:
        return "-"
    gos = [c["go"] for c in cs if c["go"] is not None]
    return "%2d/%-2d %4.2f %4d %4d %4d %5s %2d/%-2d" % (
        sum(c["win"] for c in cs), len(cs), st.mean(c["share"] for c in cs), sum(c["spk_lost"] for c in cs),
        sum(c["spikes"] for c in cs), sum(c["killed"] for c in cs), st.median(gos) if gos else "-", len(gos),
        sum(c["fired"] for c in cs))


HDR = "wins  Tish lost spk  kill  dep(med),n fired"


def table(label, ga, gb, keyf, keys, na="v5", nb="v3"):
    print("  %-18s | %-3s %-42s | %-3s %-42s" % (label, na, HDR, nb, HDR))
    for k in keys:
        ca = [cell(*ga[x]) for x in ga if keyf(x) == k and x in gb]
        cb = [cell(*gb[x]) for x in gb if keyf(x) == k and x in ga]
        print("  %-18s | %-3s %-42s | %-3s %-42s" % (k, "", fmt(ca), "", fmt(cb)))


if R["b_v5"] and R["b_v3"]:
    g5 = games("b_v5", V5)
    g3 = games("b_v3", V3)
    print("== (b) spike_raider, the four threat bots and v3; 8 combat maps, both seats, seeds 1-2 (%d / %d games)" % (len(g5), len(g3)))
    print("  wins; Tish = mean titanium share; lost = builders lost to spikes; spk = our spikes built; kill = enemy buildings")
    print("  killed by our spikes; dep = strike departure round (median), n = games it departed; fired = FIRE reached or")
    print("  enemy core hit. Same games (opponent, map, seat, seed) on both sides.")
    opps = sorted(set(k[0] for k in g5))
    table("opponent", g5, g3, lambda k: k[0], opps)
    table("map", g5, g3, lambda k: k[1], sorted(set(k[1] for k in g5)))
    table("all", g5, g3, lambda k: "all", ["all"])
    pw = [(cell(*g5[k]), cell(*g3[k])) for k in g5 if k in g3]
    print("  paired: v5 won where v3 lost %d, v3 won where v5 lost %d" % (
        sum(1 for a, b in pw if a["win"] and not b["win"]), sum(1 for a, b in pw if b["win"] and not a["win"])))
    print("  v5 losses: %s" % sorted("%s/%s/%s/s%d" % k for k in g5 if not cell(*g5[k])["win"]))
    print("  v3 losses: %s" % sorted("%s/%s/%s/s%d" % k for k in g3 if k in g5 and not cell(*g3[k])["win"]))
    sp = {}
    for d, t in g5.values():
        for k2, v in d["c3c6"][t].items():
            sp[k2] = sp.get(k2, 0) + v
    print("  v5 counters (V3 report lines): %s" % sp)
    for k in ALONE:
        if R["c_" + k]:
            ga = games("c_" + k, "bots/v5/c_report_%s.py" % k)
            print("== (c) one switch: %s (%d games) against v3 in the same games" % (k, len(ga)))
            table("opponent", ga, g3, lambda x: x[0], opps, k[:3], "v3")
            table("all", ga, g3, lambda x: "all", ["all"], k[:3], "v3")
            pw = [(cell(*ga[x]), cell(*g3[x])) for x in ga if x in g3]
            same = sum(1 for x in ga if x in g3 and {a: b for a, b in ga[x][0]["res"].items() if a != "replay"}
                       == {a: b for a, b in g3[x][0]["res"].items() if a != "replay"})
            print("  paired: %s won where v3 lost %d, v3 won where %s lost %d; result JSON identical to v3 in %d of %d" % (
                k, sum(1 for a, b in pw if a["win"] and not b["win"]), k, sum(1 for a, b in pw if b["win"] and not a["win"]),
                same, len(pw)))

print("== (a) health: every v5 game (no tracebacks, no caught exceptions, no timed-out turns)")
n = bad = 0
mx = (0, None)
for name, rs in R.items():
    for d in rs:
        for t in "AB":
            bot = d["a"] if t == "A" else d["b"]
            if not bot.startswith("bots/v5/"):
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
if R["a_v5"]:
    print("  pool maps against the starter: %s" % " ".join(
        "%s%s=%s" % (d["map"], "A" if d["a"] == V5 else "B", "W" if d["res"]["winner"] == ("A" if d["a"] == V5 else "B") else "L")
        for d in R["a_v5"]))

if R["d_v5"] and R["d_v4b"]:
    print("== (d) economy maps: v5 against v4b (same opponent, seat, seed; full result JSON)")

    def key(d, bot):
        t = "A" if d["a"] == bot else "B"
        return (d["map"], d["b"] if t == "A" else d["a"], t, d["seed"])
    b4 = {key(d, V4B): d for d in R["d_v4b"]}
    same = diff = 0
    for d in R["d_v5"]:
        e = b4.get(key(d, V5))
        a = {k: v for k, v in d["res"].items() if k != "replay"}
        b = {k: v for k, v in (e or {}).get("res", {}).items() if k != "replay"}
        if e is not None and a == b:
            same += 1
        else:
            diff += 1
            print("  DIFFERENT", key(d, V5), a, b)
    print("  identical %d, different %d; oresund titanium: %s" % (same, diff, sorted(set(
        d["res"][("a" if d["a"] == V5 else "b") + "_titanium_collected"] for d in R["d_v5"] if d["map"] == "oresund"))))
