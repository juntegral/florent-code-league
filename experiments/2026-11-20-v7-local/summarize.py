#!/usr/bin/env python3
"""v7 gate summary and the scoring of predictions.md (P1-P9) from the rungames.py records in this folder.
Only failed commands get an `EXIT n` line. Per game and seat of the bot under test: win; titanium and Voltium collected
by r200 (by the end when earlier); strike departed (store phase >= GO) and fired (FIRE or the enemy core hit);
our core HP minimum and whether we lost the core."""
import json
import os
import statistics as st

HERE = os.path.dirname(os.path.abspath(__file__))
V4D = "bots/v4d/c_report_off.py"
BOTS = {"v7": "bots/v7/c_report.py", "v4d": V4D, "off": "bots/v7/c_report_off.py", "audit": "bots/v7/c_report_audit.py",
        "repair": "bots/v7/c_report_repair.py", "rush": "bots/v7/c_report_rush.py"}


def rows(name):
    p = os.path.join(HERE, name + ".jsonl")
    return [json.loads(l) for l in open(p)] if os.path.exists(p) else []


R = {n: rows(n) for n in ["s_block", "s_rush", "a_v7", "c_v7", "c_v4d"] + ["b_" + k for k in BOTS]}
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
                out[(short(o) if o != bot else "v4d", d["map"], t, d["seed"])] = (d, t)
    return out


def cell(d, t):
    lt = d["lt"][t]
    sm = lt.get("sm") or {}
    return {"win": d["res"]["winner"] == t, "ti200": lt["ti200"], "v200": lt.get("v200", 0),
            "go": sm.get("go") is not None, "fired": sm.get("fire") is not None or lt["enemy_core_first_hit"] is not None,
            "core_min": lt.get("core_hp_min", 500),
            "core_lost": d["res"]["winner"] not in (t, None) and d["res"]["win_condition"] == "core_destroyed"}


def fmt(cs):
    if not cs:
        return "-"
    return "%2d/%-2d Ti200 %6s V200 %5s went %2d fired %2d coreLost %2d coreMin(med) %s" % (
        sum(c["win"] for c in cs), len(cs), st.median(c["ti200"] for c in cs), st.median(c["v200"] for c in cs),
        sum(c["go"] for c in cs), sum(c["fired"] for c in cs), sum(c["core_lost"] for c in cs),
        st.median(c["core_min"] for c in cs))


G = {k: games("b_" + k, v) for k, v in BOTS.items()}
opps = sorted(set(k[0] for k in G["v7"])) if G["v7"] else []
if G["v7"]:
    print("== (b) 8 combat maps, both seats, seeds 1-2: wins, median titanium / Voltium collected by r200, salvo went /")
    print("   fired, core lost, median of our core's lowest HP")
    for o in opps:
        for k in BOTS:
            cs = [cell(*G[k][x]) for x in G[k] if x[0] == o]
            print("  %-18s %-6s %s" % (o if k == "v7" else "", k, fmt(cs)))
    for k in BOTS:
        print("  %-18s %-6s %s" % ("all" if k == "v7" else "", k, fmt([cell(*v) for v in G[k].values()])))

print("== scene tests (A5)")
for n, bots in (("s_block", (V4D, BOTS["audit"])), ("s_rush", (V4D, BOTS["rush"]))):
    for bot in bots:
        g = games(n, bot)
        for o in sorted(set(k[0] for k in g)):
            print("  %-8s %-6s vs %-18s %s" % (n, short(bot) if "v4d" in bot else bot.split("_")[-1][:-3], o,
                                              fmt([cell(*g[k]) for k in g if k[0] == o])))

print("== (a) health: every v7 game (no tracebacks, no caught exceptions, no timed-out turns)")
n = bad = 0
mx = (0, None)
for name, rs in R.items():
    for d in rs:
        for t in "AB":
            bot = d["a"] if t == "A" else d["b"]
            if not bot.startswith("bots/v7/"):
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
if R["a_v7"]:
    print("  pool maps against the starter: %s" % " ".join(
        "%s%s=%s" % (d["map"], "A" if d["a"] == BOTS["v7"] else "B",
                     "W" if d["res"]["winner"] == ("A" if d["a"] == BOTS["v7"] else "B") else "L") for d in R["a_v7"]))

print("== prediction scores (predictions.md)")


def res(d):
    return {k: v for k, v in d["res"].items() if k != "replay"}


if G["off"] and G["v4d"]:
    same = sum(1 for k in G["off"] if k in G["v4d"] and res(G["off"][k][0]) == res(G["v4d"][k][0]))
    cv, c4 = games("c_v7", BOTS["v7"]), games("c_v4d", V4D)
    same2 = sum(1 for k in cv if k in c4 and res(cv[k][0]) == res(c4[k][0]))
    print("  P1 main_off = v4d on (b): %d/%d; v7 = v4d on oresund/inari: %d/%d -> %s" % (
        same, len(G["off"]), same2, len(cv), "holds" if same == len(G["off"]) and same2 == len(cv) and cv else "FALSIFIED"))
sb4 = games("s_block", V4D)
sba = games("s_block", BOTS["audit"])
pairs = [(k, sb4[k], sb4.get(("siege_drain_clean",) + k[1:])) for k in sb4 if k[0] == "entrance_blocker"]
rep = sum(1 for k, a, b in pairs if b is not None and cell(*a)["ti200"] <= 0.5 * cell(*b)["ti200"])
print("  P2 entrance_blocker: v4d Ti200 <= half of its Ti200 vs siege_drain_clean in %d of %d (>= 6) -> %s" % (
    rep, len(pairs), "holds" if rep >= 6 else "FALSIFIED: not reproduced"))
better = sum(1 for k, a, b in pairs if k in sba and cell(*sba[k])["ti200"] > cell(*a)["ti200"])
print("  P3 main_audit Ti200 > v4d's against entrance_blocker in %d of %d (>= 6) -> %s; wins audit %d v4d %d" % (
    better, len(pairs), "holds" if better >= 6 else "FALSIFIED",
    sum(cell(*sba[k])["win"] for k, a, b in pairs if k in sba), sum(cell(*a)["win"] for k, a, b in pairs)))
sr4 = games("s_rush", V4D)
srr = games("s_rush", BOTS["rush"])
lost4 = sum(cell(*v)["core_lost"] for v in sr4.values())
lostr = sum(cell(*v)["core_lost"] for v in srr.values())
print("  P4 core_rusher: v4d lost its core in %d of %d (>= 2) -> %s" % (lost4, len(sr4), "holds" if lost4 >= 2 else "FALSIFIED: not reproduced"))
print("  P5 core_rusher: main_rush lost its core in %d (v4d %d) -> %s (the sentinel-life half is in rush_scene.txt)" % (
    lostr, lost4, "holds" if lostr < lost4 else "FALSIFIED"))
if G["v7"] and G["v4d"]:
    w = {o: (sum(cell(*G["v7"][k])["win"] for k in G["v7"] if k[0] == o), sum(cell(*G["v4d"][k])["win"] for k in G["v4d"] if k[0] == o))
         for o in opps if o != "v4d"}
    wv = sum(cell(*G["v7"][k])["win"] for k in G["v7"] if k[0] == "v4d")
    print("  P6 wins v7/v4d per opponent %s; v7 vs v4d %d/32 -> %s" % (
        w, wv, "holds" if all(a >= b - 1 for a, b in w.values()) and wv >= 14 else "FALSIFIED"))
    m7 = st.median(cell(*v)["ti200"] for v in G["v7"].values())
    m4 = st.median(cell(*v)["ti200"] for v in G["v4d"].values())
    print("  P7 median Ti200 v7 %s >= v4d %s -> %s" % (m7, m4, "holds" if m7 >= m4 else "FALSIFIED"))
    th = ("spike_raider", "spike_mine_repair", "siege_drain")
    vr = st.mean(cell(*G["repair"][k])["v200"] for k in G["repair"] if k[0] in th)
    v4 = st.mean(cell(*G["v4d"][k])["v200"] for k in G["v4d"] if k[0] in th)
    print("  P8 mean V200 vs spike threats: repair %.1f >= v4d %.1f -> %s" % (vr, v4, "holds" if vr >= v4 else "FALSIFIED"))
print("  P9 health bad %d (above); CPU alone: cpu_solo.txt" % bad)
