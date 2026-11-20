#!/usr/bin/env python3
"""Gate summary for v4c (C6 + C3) from the rungames.py records in this folder. Only failed commands get an `EXIT n` line.
  (b) per opponent and per map: wins, builders lost to spikes, titanium collected at r200, the round the strike leaves
      (S_HEAD phase >= GO), for v4c and v3 in the same games (same opponent, map, seat, seed)
  ore cost of C3 per map: ores the core closed because a known spike reached them (C3 c), ores whose chain only the
      blocked tiles kept out of reach (C3 b, builder count), ore-rounds closed, ores on the board
  (a) health, (c) economy maps unchanged from v4b."""
import json
import os
import statistics as st

HERE = os.path.dirname(os.path.abspath(__file__))
V4 = "bots/v4c/c_report.py"
V3 = "bots/v3/c_report.py"
V4B = "bots/v4b/c_report.py"
ALT = {"c6only": "bots/v4c/c_report_c6only.py", "c3only": "bots/v4c/c_report_c3only.py"}


def rows(name):
    p = os.path.join(HERE, name + ".jsonl")
    if not os.path.exists(p):
        return []
    return [json.loads(l) for l in open(p)]


R = {n: rows(n) for n in ("b_v4c", "b_v3", "b_c6only", "b_c3only", "a_v4c", "c_v4c", "c_v4b")}
for n, rs in R.items():
    for d in rs:
        if d["exit"] != 0 or d["res"] is None:
            print("EXIT %s %s" % (d["exit"], d["cmd"]))


def side(d, bot):
    return "A" if d["a"] == bot else "B"


def opp(d, bot):
    return d["b"] if d["a"] == bot else d["a"]


def short(b):
    return b.split("/")[-1].replace(".py", "") if "_probe" in b else b.split("/")[1]


def games(name, bot):
    out = {}
    for d in R[name]:
        if bot not in (d["a"], d["b"]):
            continue
        o = opp(d, bot)
        t = side(d, bot)
        if o == bot:
            for t in "AB":     # a mirror game: both seats are the bot under test
                out[(short(V3), d["map"], t, d["seed"])] = (d, t)
            continue
        out[(short(o), d["map"], t, d["seed"])] = (d, t)
    return out


def med(xs):
    xs = [x for x in xs if x is not None]
    return st.median(xs) if xs else None


def cell(d, t):
    m = d["metrics"][t]
    return {"win": d["res"]["winner"] == t, "spk": m["spike_deaths"], "ti200": m["ti200"], "end200": m["end200"],
            "dep": m["depart"], "mine": m["mine_deaths"], "turns": d["res"]["turns"], "h200": m["harv200"]}


def table(label, gA, gB, keyf, keys):
    print("  %-22s | %-41s | %-41s" % (label, "v4c: wins spkDeaths ti200(med) depart(med,n)", "v3:  wins spkDeaths ti200(med) depart(med,n)"))
    for k in keys:
        ca = [cell(*gA[x]) for x in gA if keyf(x) == k]
        cb = [cell(*gB[x]) for x in gB if keyf(x) == k and x in gA]
        def fmt(cs):
            if not cs:
                return "-"
            dep = [c["dep"] for c in cs if c["dep"] is not None]
            return "%2d/%-2d %3d %7s %7s,%-2d" % (sum(c["win"] for c in cs), len(cs), sum(c["spk"] for c in cs),
                                                   med([c["ti200"] for c in cs]), med(dep), len(dep))
        print("  %-22s | %-41s | %-41s" % (k, fmt(ca), fmt(cb)))


if R["b_v4c"] and R["b_v3"]:
    g4 = games("b_v4c", V4)
    g3 = games("b_v3", V3)
    missing = [k for k in g4 if k not in g3]
    print("== (b) threat bots and v3, 8 combat maps, both seats, seeds 1-2 (%d v4c games, %d v3 games, unmatched %d)" % (
        len(g4), len(g3), len(missing)))
    print("  ti200: titanium collected by r200 (by the end if earlier); depart: first round the strike phase is GO or later,")
    print("  median over the games where it left, n = how many left; spkDeaths: builders removed in a round a")
    print("  neighbouring enemy spike fired and hit them (metrics.py)")
    opps = sorted(set(k[0] for k in g4))
    table("opponent", g4, g3, lambda k: k[0], opps)
    maps = sorted(set(k[1] for k in g4))
    table("map", g4, g3, lambda k: k[1], maps)
    table("all", g4, g3, lambda k: "all", ["all"])
    # same game, both bots: paired comparisons
    pw = [(cell(*g4[k]), cell(*g3[k])) for k in g4 if k in g3]
    print("  paired games: v4c won where v3 lost %d, v3 won where v4c lost %d; spike deaths v4c %d / v3 %d;" % (
        sum(1 for a, b in pw if a["win"] and not b["win"]), sum(1 for a, b in pw if b["win"] and not a["win"]),
        sum(a["spk"] for a, b in pw), sum(b["spk"] for a, b in pw)))
    print("  ti200 v4c > v3 in %d, < in %d, = in %d; strike left earlier in v4c %d, later %d, same %d, only v4c %d, only v3 %d" % (
        sum(1 for a, b in pw if a["ti200"] > b["ti200"]), sum(1 for a, b in pw if a["ti200"] < b["ti200"]),
        sum(1 for a, b in pw if a["ti200"] == b["ti200"]),
        sum(1 for a, b in pw if a["dep"] is not None and b["dep"] is not None and a["dep"] < b["dep"]),
        sum(1 for a, b in pw if a["dep"] is not None and b["dep"] is not None and a["dep"] > b["dep"]),
        sum(1 for a, b in pw if a["dep"] is not None and b["dep"] is not None and a["dep"] == b["dep"]),
        sum(1 for a, b in pw if a["dep"] is not None and b["dep"] is None),
        sum(1 for a, b in pw if a["dep"] is None and b["dep"] is not None)))
    print("  builders spawned in reach of a standing enemy spike: v4c %d, v3 %d; builders spawned: v4c %d, v3 %d" % (
        sum(g4[k][0]["metrics"][g4[k][1]].get("spawn_in_reach", 0) for k in g4),
        sum(g3[k][0]["metrics"][g3[k][1]].get("spawn_in_reach", 0) for k in g4 if k in g3),
        sum(g4[k][0]["metrics"][g4[k][1]]["builders_built"] for k in g4),
        sum(g3[k][0]["metrics"][g3[k][1]]["builders_built"] for k in g4 if k in g3)))
    print("  losses v4c: %s" % sorted("%s/%s/%s/s%d" % k for k in g4 if not cell(*g4[k])["win"]))
    print("  losses v3:  %s" % sorted("%s/%s/%s/s%d" % k for k in g3 if k in g4 and not cell(*g3[k])["win"]))
    for nm, bot in ALT.items():
        if R["b_" + nm]:
            ga = games("b_" + nm, bot)
            print("== (b) one change at a time: %s (%d games) against v3 in the same games" % (nm, len(ga)))
            table("opponent", ga, g3, lambda k: k[0], opps)
            table("map", ga, g3, lambda k: k[1], maps)
            table("all", ga, g3, lambda k: "all", ["all"])
            pw = [(cell(*ga[k]), cell(*g3[k])) for k in ga if k in g3]
            print("  paired: %s won where v3 lost %d, v3 won where %s lost %d; ti200 higher %d, lower %d, equal %d" % (
                nm, sum(1 for a, b in pw if a["win"] and not b["win"]), nm,
                sum(1 for a, b in pw if b["win"] and not a["win"]), sum(1 for a, b in pw if a["ti200"] > b["ti200"]),
                sum(1 for a, b in pw if a["ti200"] < b["ti200"]), sum(1 for a, b in pw if a["ti200"] == b["ti200"])))
    print("== ore cost of C3 per map (v4c, the games of (b); sums over games, ore tiles counted once per game)")
    print("  closed: ores the core closed (C3 c); chainLost: ores a chain within the limit reaches only through blocked tiles")
    print("  (C3 b); lost/game: both together, each ore once per game, mean per game, and as a share of the ores on the board")
    print("  %-9s %5s %9s %9s %9s %14s %10s %8s %8s | %s" % ("map", "games", "ores/game", "closed", "chainLost", "lost/game", "oreRounds",
                                                     "h200 v4c", "h200 v3", "spawn tiles skipped, holds, young deaths, spike deaths seen"))
    for mp in maps:
        ks = [k for k in g4 if k[1] == mp]
        ores = closed = lost = orr = sk = ho = yo = sd = uni = 0
        h4 = []
        h3 = []
        for k in ks:
            d, t = g4[k]
            c = d["c3c6"][t]
            ores += c.get("ores", 0)
            closed += len(c.get("closed_ever", []))
            lost += len(set(c.get("c3_lost", [])))
            W = d["metrics"][t]["W"]
            uni += len(set(tuple(o) for o in c.get("closed_ever", [])) | set((i % W, i // W) for i in c.get("c3_lost", [])))
            orr += c.get("ore_rounds", 0)
            sk += c.get("spawn_tile_skips", 0)
            ho += c.get("holds", 0)
            yo += c.get("young", 0)
            sd += c.get("spk_deaths", 0) + c.get("spk_deaths_hit", 0)
            h4.append(d["metrics"][t]["harv200"])
            if k in g3:
                h3.append(g3[k][0]["metrics"][g3[k][1]]["harv200"])
        n = len(ks)
        print("  %-9s %5d %9.1f %9d %9d %7.2f (%3.0f%%) %10d %8s %8s | %d, %d, %d, %d" % (
            mp, n, ores / n, closed, lost, uni / n, 100.0 * uni / max(1, ores), orr, med(h4), med(h3), sk, ho, yo, sd))
    print("== C6: attacks on one target (the most in a game) and builder attack Ti, v4c and v3 in the same games")
    for o in opps:
        ks = [k for k in g4 if k[0] == o and k in g3]
        def agg(g):
            ms = [g[k][0]["metrics"][g[k][1]] for k in ks]
            return "attacks %5d (max/tile %3d) gunner shots %5d (max/tile %3d)" % (
                sum(m["attacks"] for m in ms), max(m["attacks_max_tile"] for m in ms),
                sum(m["gun_shots"] for m in ms), max(m["gun_max_tile"] for m in ms))
        print("  %-18s v4c %s | v3 %s" % (o, agg(g4), agg(g3)))
    sw = sum(d["c3c6"][t].get("sweep_skip", 0) for d, t in g4.values())
    gs = sum(d["c3c6"][t].get("gun_skip", 0) for d, t in g4.values())
    tg = sum(d["c3c6"][t].get("sweep_ti_gate", 0) for d, t in g4.values())
    ms = sum(d["c3c6"][t].get("mine_skip", 0) for d, t in g4.values())
    print("  C6 counters over the v4c games: sweep targets left as repaired %d, mine tiles avoided %d, gunner targets left %d,"
          " sweep turns held for the salvo titanium %d" % (sw, ms, gs, tg))

print("== (a)+(b)+(c) health: every v4c game (no tracebacks, no caught exceptions, no timed-out turns)")
bad = n = 0
mx = (0, None)
for name in ("a_v4c", "b_v4c", "c_v4c", "b_c6only", "b_c3only"):
    for d in R[name]:
        for t in "AB":
            bot = d["a"] if t == "A" else d["b"]
            if not bot.startswith("bots/v4c/"):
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
print("  games checked %d, bad %d; largest turn time %d us (%s; under 4 parallel games)" % (n, bad, mx[0], mx[1]))
if R["a_v4c"]:
    print("  (a) pool maps against the starter: %s" % " ".join(
        "%s%s=%s" % (d["map"], side(d, V4), "W" if d["res"]["winner"] == side(d, V4) else "L") for d in R["a_v4c"]))

if R["c_v4c"] and R["c_v4b"]:
    print("== (c) economy maps: v4c against v4b, same opponent, seat, seed")

    def ckey(d, bot):
        return (d["map"], opp(d, bot), side(d, bot), d["seed"])
    b4 = {ckey(d, V4B): d for d in R["c_v4b"]}
    same = diff = 0
    star = []
    for d in R["c_v4c"]:
        k = ckey(d, V4)
        e = b4.get(k)
        t = side(d, V4)
        if e is None:
            print("  missing v4b game", k)
            diff += 1
            continue
        lw = t.lower()
        if k[1] == "bots/starter":
            # the starter draws unseeded random numbers, and on inari its play moves our numbers (v4b differs from
            # its own earlier run, experiments/2026-11-20-v4b-local/eco_v4b.jsonl): listed, not compared
            star.append("%s%s s%d v4c %d / v4b %d" % (k[0], t, k[3], d["res"][lw + "_titanium_collected"],
                                                     e["res"][lw + "_titanium_collected"]))
            continue
        a = dict(d["res"]); b = dict(e["res"]); a.pop("replay", None); b.pop("replay", None)
        if a == b:
            same += 1
        else:
            diff += 1
            print("  DIFFERENT", k, a, b)
        if d["seed"] == 1 and k[1] == V3:
            print("  %s %s vs %-6s ti=%d" % (k[0], t, short(k[1]), d["res"][lw + "_titanium_collected"]))
    print("  against v3 and v2 (full result JSON): identical %d, different %d" % (same, diff))
    print("  against the starter (not compared): " + "; ".join(star))
