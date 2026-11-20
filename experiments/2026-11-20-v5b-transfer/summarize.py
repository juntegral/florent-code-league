"""Tables from measure.py outputs. Usage:
  python3 -I experiments/2026-11-20-v5b-transfer/summarize.py server_games.jsonl local_measured.jsonl"""
import json
import statistics as stt
import sys
from collections import defaultdict

SV = [json.loads(l) for l in open(sys.argv[1])]
LC = [json.loads(l) for l in open(sys.argv[2])]
MAPS = ("senja", "oresund", "fano", "dovre", "hallands", "tjorn", "heimaey")
TEAMS = ("we eat rocks", "Merch Trader", "Cookie SE", "AlphaDuck", "O(1)")


def bkill(d):
    """enemy buildings (not builders) killed by spikes, from measure.py killed_by_my_spikes"""
    return sum(v for k, v in d.items() if k != "builder_bot")


def lost_spikes(d):
    return sum(d.values())


def row(g):
    u, t = g["spikes"]["us"], g["spikes"]["them"]
    eh = g["enemy_core_first_hit"]
    oh = g["our_core_first_hit"]
    return {
        "W": int(g["won"]), "end": g["end_round"], "wc": g["win_condition"][:5],
        "spk": u["spikes_built"], "hc": u["spike_class"]["hc_like"], "fw": u["spike_class"]["fw_like"],
        "oth": u["spike_class"]["other"], "kill": bkill(u["killed_by_my_spikes"]),
        "kill_espk": u["killed_by_my_spikes"].get("spike", 0),
        "kill_bld": u["killed_by_my_spikes"].get("builder_bot", 0),
        "eheal4": t["heals_on_own_spike_near_enemy_core"], "eheal8": t["heals_on_own_spike_near_enemy_core_wide"],
        "eheal_all": t["heals_on_own_spike"], "uheal_spk": u["heals_on_own_spike"],
        "uspk_lost": lost_spikes(u["spikes_lost"]), "uspk_lost_by": u["spikes_lost"],
        "blost_spk": g["builders_lost"]["us"].get("spike", 0), "blost_all": sum(g["builders_lost"]["us"].values()),
        "conn100": g["conn"]["us"]["100"], "conn200": g["conn"]["us"]["200"],
        "tconn100": g["conn"]["them"]["100"], "tconn200": g["conn"]["them"]["200"],
        "ti100": g["ti"]["us"]["100"], "ti200": g["ti"]["us"]["200"],
        "tti100": g["ti"]["them"]["100"], "tti200": g["ti"]["them"]["200"],
        "go": g["strike_go"], "fire": g["strike_fire"], "mode": g["strike_mode"],
        "ehit": eh["round"] if eh else None, "ohit": oh["round"] if oh else None,
        "cut200": [x for x in g["series"] if x[0] == 200],
        # opponent profile
        "t_spk": t["spikes_built"], "t_first": t["spike_first_round"], "t_near4": t["spikes_near_enemy_core"],
        "t_near8": t["spikes_near_enemy_core_wide"], "t_touch": t["spikes_touching_enemy_chain"],
        "t_fw": t["spike_class"]["fw_like"], "t_mines": t["mines_built"], "t_turrets": t["turrets_built"],
        "t_builders": t["builders_spawned"], "t_kill": bkill(t["killed_by_my_spikes"]),
        "t_kill_bld": t["killed_by_my_spikes"].get("builder_bot", 0),
        "t_spk_lost": lost_spikes(t["spikes_lost"]), "t_spk_lost_by": t["spikes_lost"],
        "t_heal_total": t["heals_total"], "t_heal_core": t["heals_on_own_core"],
    }


def fmt(v):
    return "-" if v is None else str(v)


def mean(xs):
    xs = [x for x in xs if x is not None]
    return round(stt.mean(xs), 2) if xs else None


def frac(xs):
    return "%d/%d" % (sum(1 for x in xs if x is not None), len(xs))


COLS = ("W", "end", "spk", "hc", "fw", "oth", "kill", "kill_espk", "eheal4", "eheal8", "uheal_spk", "uspk_lost",
        "blost_spk", "conn100", "conn200", "ti100", "ti200", "go", "fire", "ehit", "ohit")

print("== 1. server set top5, per pair (opponent, map): v3 run 1 / v3 run 2 / v6 (version 6 = bots/v5b)")
print("   spk = our spikes built (hc = home_clear-like, fw = forward-like, oth = other); kill = enemy buildings killed by")
print("   our spikes (kill_espk = of them enemy spikes); eheal4/8 = enemy heals on their spikes within 4/8 of our core;")
print("   uheal_spk = our heals on our spikes; uspk_lost = our spikes destroyed; blost_spk = our builders lost to spikes;")
print("   conn = our connected harvesters (graphfeat); ti = our titanium collected; go/fire = strike departure / first FIRE;")
print("   ehit / ohit = first round the enemy / our core was hit")
print("   %-13s %-8s %-4s " % ("opponent", "map", "ver") + " ".join("%6s" % c[:6] for c in COLS))
idx = defaultdict(dict)
for g in SV:
    idx[(g["opponent"], g["map"])][(g["version"], g["run"])] = g
for tm in TEAMS:
    for m in MAPS:
        for key in ((3, 1), (3, 2), (6, 1)):
            g = idx[(tm, m)].get(key)
            r = row(g)
            print("   %-13s %-8s v%d.%d " % (tm[:13], m, key[0], key[1]) + " ".join("%6s" % fmt(r[c]) for c in COLS))
print()
print("   our spikes destroyed, by cause (v6 server games with >= 1):")
for tm in TEAMS:
    for m in MAPS:
        r = row(idx[(tm, m)][(6, 1)])
        if r["uspk_lost"]:
            print("     %-13s %-8s %s" % (tm[:13], m, r["uspk_lost_by"]))


def group(rs, name):
    R = [row(g) for g in rs]
    n = len(R)
    war = [r for r in R if r["mode"] == "war"]
    out = {"group": name, "games": n, "wins": sum(r["W"] for r in R)}
    for c in ("spk", "hc", "fw", "oth", "kill", "kill_espk", "kill_bld", "eheal4", "eheal8", "eheal_all", "uheal_spk",
              "uspk_lost", "blost_spk", "blost_all", "conn100", "conn200", "ti100", "ti200", "tconn200", "tti200",
              "t_spk", "t_near4", "t_near8", "t_touch", "t_fw", "t_mines", "t_builders", "t_kill", "t_kill_bld",
              "t_spk_lost", "t_heal_total", "t_heal_core"):
        out[c] = round(sum((r[c] or 0) for r in R) / n, 2) if n else None
    out["games_with_spikes"] = sum(1 for r in R if r["spk"])
    out["games_with_hc"] = sum(1 for r in R if r["hc"])
    out["games_with_fw"] = sum(1 for r in R if r["fw"])
    out["war_games"] = len(war)
    out["go_n"] = frac([r["go"] for r in war])
    out["fire_n"] = frac([r["fire"] for r in war])
    out["go_med"] = stt.median([r["go"] for r in war if r["go"] is not None]) if any(r["go"] is not None for r in war) else None
    out["fire_med"] = stt.median([r["fire"] for r in war if r["fire"] is not None]) if any(r["fire"] is not None for r in war) else None
    out["ehit_n"] = frac([r["ehit"] for r in R])
    out["ehit_med"] = stt.median([r["ehit"] for r in R if r["ehit"] is not None]) if any(r["ehit"] is not None for r in R) else None
    out["ohit_n"] = frac([r["ohit"] for r in R])
    out["ohit_med"] = stt.median([r["ohit"] for r in R if r["ohit"] is not None]) if any(r["ohit"] is not None for r in R) else None
    tur = defaultdict(int)
    for r in R:
        for k, v in r["t_turrets"].items():
            tur[k] += v
    out["t_turrets_per_game"] = {k: round(v / n, 2) for k, v in sorted(tur.items())}
    first = [r["t_first"] for r in R if r["t_first"] is not None]
    out["t_first_med"] = stt.median(first) if first else None
    lb = defaultdict(int)
    for r in R:
        for k, v in r["uspk_lost_by"].items():
            lb[k] += v
    out["uspk_lost_by_total"] = dict(lb)
    tlb = defaultdict(int)
    for r in R:
        for k, v in r["t_spk_lost_by"].items():
            tlb[k] += v
    out["t_spk_lost_by_total"] = dict(tlb)
    return out


GROUPS = [
    ("server v3 run1", [g for g in SV if g["version"] == 3 and g["run"] == 1]),
    ("server v3 run2", [g for g in SV if g["version"] == 3 and g["run"] == 2]),
    ("server v6", [g for g in SV if g["version"] == 6]),
    ("local v3 vs spike_raider", [g for g in LC if g["version"] == 3]),
    ("local v6 vs spike_raider", [g for g in LC if g["version"] == 6]),
]
for tm in TEAMS:
    GROUPS.append(("server v3 both runs / " + tm, [g for g in SV if g["version"] == 3 and g["opponent"] == tm]))
    GROUPS.append(("server v6 / " + tm, [g for g in SV if g["version"] == 6 and g["opponent"] == tm]))
G = [group(rs, nm) for nm, rs in GROUPS]
print()
print("== 2. group means per game (sums / games; strike columns over war-mode games)")
KEYS = ("games", "wins", "spk", "hc", "fw", "oth", "games_with_spikes", "games_with_hc", "games_with_fw", "kill",
        "kill_espk", "kill_bld", "uheal_spk", "eheal4", "eheal8", "eheal_all", "uspk_lost", "uspk_lost_by_total",
        "blost_spk", "blost_all", "conn100", "conn200", "tconn200", "ti100", "ti200", "tti200", "war_games", "go_n",
        "go_med", "fire_n", "fire_med", "ehit_n", "ehit_med", "ohit_n", "ohit_med")
for o in G[:5]:
    print("   " + o["group"])
    print("     " + ", ".join("%s=%s" % (k, o[k]) for k in KEYS))
print()
print("== 3. opponent profile per game (their side): top five on the server (v3 and v6 games pooled) vs spike_raider (local)")
PK = ("t_spk", "t_first_med", "t_near4", "t_near8", "t_touch", "t_fw", "t_mines", "t_turrets_per_game", "t_builders",
      "eheal_all", "eheal4", "eheal8", "t_heal_total", "t_heal_core", "t_kill", "t_kill_bld", "t_spk_lost",
      "t_spk_lost_by_total", "tti200", "tconn200")
pool = {"top5 all (server, v3+v6)": [g for g in SV], "spike_raider (local, v3+v6)": LC}
for tm in TEAMS:
    pool["top5 " + tm] = [g for g in SV if g["opponent"] == tm]
for nm, rs in pool.items():
    o = group(rs, nm)
    print("   %-28s " % nm + ", ".join("%s=%s" % (k, o[k]) for k in PK))
print()
print("== 4. per opponent, v3 (both runs) vs v6 on the server")
for o in G[5:]:
    print("   %-36s " % o["group"] + ", ".join("%s=%s" % (k, o[k]) for k in (
        "games", "wins", "spk", "hc", "fw", "kill", "eheal4", "uspk_lost", "blost_spk", "conn200", "ti200", "go_n",
        "fire_n", "ehit_n")))
print()
print("== 5. paired differences v6 - mean(v3 runs), server (35 pairs) and local (28 pairs: same map, seed, seat)")


def pdiff(pairs, name):
    ks = ("W", "spk", "kill", "blost_spk", "conn100", "conn200", "ti100", "ti200")
    d = {k: [] for k in ks}
    flips = {"v6_better": 0, "v6_worse": 0}
    for a_list, b in pairs:
        ra = [row(a) for a in a_list]
        rb = row(b)
        for k in ks:
            va = [r[k] for r in ra if r[k] is not None]
            if va and rb[k] is not None:
                d[k].append(rb[k] - stt.mean(va))
        wa = stt.mean(r["W"] for r in ra)
        if rb["W"] > wa:
            flips["v6_better"] += 1
        elif rb["W"] < wa:
            flips["v6_worse"] += 1
    out = []
    for k in ks:
        xs = d[k]
        if len(xs) > 1:
            se = stt.stdev(xs) / len(xs) ** 0.5
            out.append("%s %+.2f (SE %.2f, n %d)" % (k, stt.mean(xs), se, len(xs)))
    print("   %s: %s; win pairs: %s" % (name, "; ".join(out), flips))


sp = [([idx[(tm, m)][(3, 1)], idx[(tm, m)][(3, 2)]], idx[(tm, m)][(6, 1)]) for tm in TEAMS for m in MAPS]
pdiff(sp, "server")
sp_war = [p for p in sp if p[1]["strike_mode"] == "war"]
pdiff(sp_war, "server war maps")
li = {}
for g in LC:
    li[(g["map"], g["seed"], g["us"], g["version"])] = g
lp = [([li[(m, s, u, 3)]], li[(m, s, u, 6)]) for (m, s, u, v) in li if v == 6]
pdiff(lp, "local")
lp_war = [p for p in lp if p[1]["strike_mode"] == "war"]
pdiff(lp_war, "local war maps")
print()
print("== 6. local per game (v3 | v6), spike_raider")
for (m, s, u, v) in sorted(li):
    if v != 6:
        continue
    a, b = row(li[(m, s, u, 3)]), row(li[(m, s, u, 6)])
    print("   %-8s s%d %s | " % (m, s, u) + " ".join("%s=%s/%s" % (c, fmt(a[c]), fmt(b[c])) for c in (
        "W", "spk", "hc", "kill", "kill_espk", "blost_spk", "conn200", "ti200", "go", "fire", "t_spk", "t_near4")))
print()
print("== 7. time series (graphfeat every 5 rounds): mean our / their connected harvesters among games still running;")
print("   our spike placements by Chebyshev distance to our core (bins), loss win conditions")
RB = (25, 50, 75, 100, 150, 200, 250, 300)
for nm, rs in GROUPS[:5]:
    cells = []
    for rr in RB:
        xs = [x for g in rs for x in g["series"] if x[0] == rr]
        if xs:
            cells.append("r%d %.2f/%.2f (n %d)" % (rr, stt.mean(x[1] for x in xs), stt.mean(x[2] for x in xs), len(xs)))
    bins = defaultdict(int)
    for g in rs:
        for t in g["spikes"]["us"]["spike_tiles"]:
            d = t[5]
            bins["<=2" if d <= 2 else "3-4" if d <= 4 else "5-8" if d <= 8 else ">8"] += 1
    lw = defaultdict(int)
    for g in rs:
        if not g["won"]:
            lw[g["win_condition"]] += 1
    print("   %-26s conn us/them: %s" % (nm, "; ".join(cells)))
    print("   %-26s our spikes by distance to our core: %s; losses by: %s" % ("", dict(bins), dict(lw)))
