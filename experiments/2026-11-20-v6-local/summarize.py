#!/usr/bin/env python3
"""v6 gate summary and the scoring of predictions.md (P1-P10) from the rungames.py records in this folder.
Only failed commands get an `EXIT n` line. Per game and seat of the bot under test: win; fired = the strike reached
FIRE (store phase, strikemeter.py) or our turrets hit the enemy core (losstag); go -> fire delay; the plan.md change 1
symptom (squad arrived, stock >= 140, titanium < 420 for more than 100 rounds); titanium share at the end."""
import json
import os
import statistics as st

HERE = os.path.dirname(os.path.abspath(__file__))
V6 = "bots/v6/c_report.py"
V4D = "bots/v4d/c_report_off.py"
ALONE = {"budget": "bots/v6/c_report_budget.py", "repair": "bots/v6/c_report_repair.py", "off": "bots/v6/c_report_off.py"}


def rows(name):
    p = os.path.join(HERE, name + ".jsonl")
    return [json.loads(l) for l in open(p)] if os.path.exists(p) else []


R = {n: rows(n) for n in ["scene_ga", "scene_na", "scene_da", "c_v6", "c_v4d", "c_budget", "c_repair", "c_off", "a_v6",
                          "d_v6", "d_v4d"]}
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
    tot = lt["ti_us"] + lt["ti_them"]
    fired = sm.get("fire") is not None or lt["enemy_core_first_hit"] is not None
    return {"win": d["res"]["winner"] == t, "fired": fired, "go": sm.get("go"), "fire": sm.get("fire"),
            "delay": (sm["fire"] - sm["go"]) if sm.get("fire") is not None and sm.get("go") is not None else None,
            "short100": sm.get("ready_short_max", 0) > 100, "share": lt["ti_us"] / tot if tot else 0.5,
            "lock": sm.get("lock_rounds", 0), "reopened": d["c3c6"][t].get("reopened", 0)}


def fmt(cs):
    if not cs:
        return "-"
    dl = [c["delay"] for c in cs if c["delay"] is not None]
    return "%2d/%-2d fired %2d (won %2d) not fired %2d (won %2d) delay %5s short>100 %d share %.2f" % (
        sum(c["win"] for c in cs), len(cs), sum(c["fired"] for c in cs), sum(c["fired"] and c["win"] for c in cs),
        sum(not c["fired"] for c in cs), sum((not c["fired"]) and c["win"] for c in cs),
        st.median(dl) if dl else "-", sum(c["short100"] for c in cs), st.mean(c["share"] for c in cs))


def by_opp(g, opps):
    return {o: [cell(*g[k]) for k in g if k[0] == o] for o in opps}


print("== (b) scene tests, senja, seats A/B x seeds 1-2")
for n, bot in (("scene_ga", V4D), ("scene_na", V4D), ("scene_da", V6)):
    g = games(n, bot)
    cs = [cell(*v) for v in g.values()]
    print("  %-9s %-4s %s" % (n, short(bot), fmt(cs)))
    for k, (d, t) in sorted(g.items()):
        sm = d["lt"][t].get("sm")
        print("     %s %s s%d win=%s turns=%d %s" % (k[0], t, k[3], d["res"]["winner"] == t, d["res"]["turns"], sm))

g6 = games("c_v6", V6)
g4 = games("c_v4d", V4D)
opps = sorted(set(k[0] for k in g6))
if g6 and g4:
    print("== (c) 8 combat maps, both seats, seeds 1-2: wins, salvo fired (won) / not fired (won), median go->fire delay,")
    print("   games with the 'ready, stock >= 140, Ti < 420' run > 100 rounds, mean titanium share")
    a6, a4 = by_opp(g6, opps), by_opp(g4, opps)
    for o in opps:
        print("  %-18s v6  %s" % (o, fmt(a6[o])))
        print("  %-18s v4d %s" % ("", fmt(a4[o])))
    print("  %-18s v6  %s" % ("all", fmt(sum(a6.values(), []))))
    print("  %-18s v4d %s" % ("", fmt(sum(a4.values(), []))))
    for k, path in ALONE.items():
        ga = games("c_" + k, path)
        if ga:
            aa = by_opp(ga, opps)
            print("  -- %s alone" % k)
            for o in opps:
                print("  %-18s %-4s %s" % (o, k[:4], fmt(aa[o])))
            print("  %-18s %-4s %s" % ("all", k[:4], fmt(sum(aa.values(), []))))

print("== (a) health: every v6 game (no tracebacks, no caught exceptions, no timed-out turns)")
n = bad = 0
mx = (0, None)
for name, rs in R.items():
    for d in rs:
        for t in "AB":
            bot = d["a"] if t == "A" else d["b"]
            if not bot.startswith("bots/v6/"):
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
if R["a_v6"]:
    print("  pool maps against the starter: %s" % " ".join(
        "%s%s=%s" % (d["map"], "A" if d["a"] == V6 else "B", "W" if d["res"]["winner"] == ("A" if d["a"] == V6 else "B") else "L")
        for d in R["a_v6"]))

print("== prediction scores (predictions.md)")


def res(d):
    return {k: v for k, v in d["res"].items() if k != "replay"}


def ident(gx, gy):
    same = sum(1 for k in gx if k in gy and res(gx[k][0]) == res(gy[k][0]))
    return same, len(gx)


go = games("c_off", ALONE["off"])
s1, n1 = ident(go, g4) if go else (0, 0)
dv6 = games("d_v6", V6)
dv4 = games("d_v4d", V4D)
s2, n2 = ident(dv6, dv4) if dv6 else (0, 0)
print("  P1 main_off = v4d on (c): %d/%d; v6 = v4d on oresund/inari: %d/%d -> %s" % (
    s1, n1, s2, n2, "holds" if s1 == n1 and s2 == n2 and n1 and n2 else "FALSIFIED"))
ga = [cell(*v) for v in games("scene_ga", V4D).values()]
p2 = sum(c["short100"] for c in ga)
print("  P2 scene (ga) symptom in %d of %d (needs >= 2) -> %s" % (p2, len(ga), "holds" if p2 >= 2 else "FALSIFIED: not reproduced"))
na = [cell(*v) for v in games("scene_na", V4D).values()]
went = [c for c in na if c["go"] is not None]
ok = sum(1 for c in went if c["delay"] is not None and c["delay"] <= 70)
print("  P3 scene (na): fired within 70 rounds of going in %d of %d that went (needs >= 3/4) -> %s; delays %s" % (
    ok, len(went), "holds" if went and ok * 4 >= 3 * len(went) else "FALSIFIED", [c["delay"] for c in na]))
da = [cell(*v) for v in games("scene_da", V6).values()]
print("  P4 scene (da): fired %d of %d (>= 3), losses %d vs (ga) %d -> %s" % (
    sum(c["fired"] for c in da), len(da), sum(not c["win"] for c in da), sum(not c["win"] for c in ga),
    "holds" if sum(c["fired"] for c in da) >= 3 and sum(not c["win"] for c in da) <= sum(not c["win"] for c in ga) else "FALSIFIED"))
if g6 and g4:
    a6, a4 = by_opp(g6, opps), by_opp(g4, opps)
    fs6 = sum(c["fired"] for c in a6["siege_drain"])
    fs4 = sum(c["fired"] for c in a4["siege_drain"])
    worse = [o for o in opps if o != "siege_drain" and sum(c["fired"] for c in a6[o]) <= sum(c["fired"] for c in a4[o]) - 2]
    print("  P5 fired vs siege_drain v6 %d > v4d %d; others with v6 fired >= 2 fewer: %s -> %s" % (
        fs6, fs4, worse, "holds" if fs6 > fs4 and not worse else "FALSIFIED"))
    dl = [c["delay"] for c in sum(a6.values(), []) if c["delay"] is not None]
    md = st.median(dl) if dl else None
    print("  P6 median go->fire delay v6 %s (<= 70) -> %s" % (md, "holds" if md is not None and md <= 70 else "FALSIFIED"))
    w6 = sum(c["win"] for c in a6["siege_drain"])
    w4 = sum(c["win"] for c in a4["siege_drain"])
    wv = sum(c["win"] for c in a6["v4d"])
    print("  P7 wins vs siege_drain v6 %d >= v4d %d; v6 vs v4d %d/%d (>= 16) -> %s" % (
        w6, w4, wv, len(a6["v4d"]), "holds" if w6 >= w4 and wv >= 16 else "FALSIFIED"))
    p8 = {o: (sum(c["win"] for c in a6[o]), sum(c["win"] for c in a4[o])) for o in ("spike_raider", "spike_mine_repair", "early_sentinel")}
    print("  P8 wins v6/v4d %s (v6 >= v4d - 1 each) -> %s" % (p8, "holds" if all(a >= b - 1 for a, b in p8.values()) else "FALSIFIED"))
    gr = games("c_repair", ALONE["repair"])
    if gr:
        th = [k for k in gr if k[0] in ("spike_raider", "spike_mine_repair", "siege_drain")]
        reo = sum(1 for k in th if cell(*gr[k])["reopened"] > 0)
        sr = st.mean(cell(*gr[k])["share"] for k in th)
        s4 = st.mean(cell(*g4[k])["share"] for k in th if k in g4)
        print("  P9 repair alone: reopened > 0 in %d of %d threat games (>= half); share %.4f vs v4d %.4f -> %s" % (
            reo, len(th), sr, s4, "holds" if reo * 2 >= len(th) and sr >= s4 - 0.01 else "FALSIFIED"))
print("  P10 health: bad %d (see above); CPU alone: cpu_solo.txt" % bad)
