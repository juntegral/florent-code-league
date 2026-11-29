"""Tables for the fluid-strategy study from fluid_sides.jsonl (extract_fluid.py). Usage:
python3 -I experiments/2026-11-29-fluid-strategy/tables.py > experiments/2026-11-29-fluid-strategy/tables.txt
Sections: T1 typing features by opponent, T2 the r80 typing rule and what it predicts, T3 hitting windows (defender),
T4 reaction latency, T5 ammo pool use. oresund (the pulse map, top7 README) is left out of T1-T2 and T5."""
import json
import os
from statistics import median

HERE = os.path.dirname(os.path.abspath(__file__))
R = [json.loads(l) for l in open(os.path.join(HERE, "fluid_sides.jsonl"))]
TEAMS = ["Clankers", "Pantheon", "Merch Trader", "Fable Maximus", "TF", "O(1)", "Erebus", "us"]


def med(xs):
    xs = [x for x in xs if x is not None]
    return round(median(xs), 1) if xs else None


def frac(xs):
    xs = [x for x in xs if x is not None]
    return "%d%%" % round(100 * sum(1 for x in xs if x) / len(xs)) if xs else "-"


def s80(r, k):
    return (r.get("seen80") or {}).get(k, 0)


print("rows", len(R), "games", len({r["gid"] for r in R}))
NO = [r for r in R if r["map"] != "oresund"]

print("\n== T1. What T sees of the opponent O by r80 (rows grouped by O; medians; oresund out)")
print("%-14s %4s %5s %5s %5s %5s %5s %6s %6s %6s %6s %6s" % ("O", "n", "bot", "harv", "spk", "spkN", "tur", "launch", "bOwnS", "loss", "1bOwn", "1spkN"))
for o in TEAMS:
    rs = [r for r in NO if r["opp"] == o]
    if not rs:
        continue
    print("%-14s %4d %5s %5s %5s %5s %5s %6s %6s %6s %6s %6s" % (
        o, len(rs), med([s80(r, "builder_bot") for r in rs]), med([s80(r, "harvester") for r in rs]),
        med([s80(r, "spike") for r in rs]), med([r.get("spike_near80") for r in rs]),
        frac([s80(r, "sentinel") + s80(r, "gunner") > 0 for r in rs]), frac([s80(r, "launcher") > 0 for r in rs]),
        med([r.get("b_own_side_max80") for r in rs]), med([r.get("my_line_losses80") for r in rs]),
        med([r["first_seen"]["builder_own_side"] for r in rs]), med([r["first_seen"]["spike_near"] for r in rs])))
print("cols: bot/harv/spk = distinct O builders/harvesters/spikes T has seen by r80; spkN = O spikes seen near T's core or lines;")
print("      tur = share of games T saw an O gunner/sentinel by r80; launch = saw an O launcher; bOwnS = max O builders seen at once")
print("      on T's side; loss = T line tiles (conveyor/splitter/harvester) killed by r80; 1bOwn/1spkN = first round seen")


def typ(r):
    """The r80 typing rule (fixed before T2 was printed; see README 2.2). Order matters."""
    if s80(r, "sentinel") + s80(r, "gunner") > 0:
        return "rush"
    if (r.get("spike_near80") or 0) >= 2 or (r.get("my_line_losses80") or 0) >= 4:
        return "harass"
    return "eco"


print("\n== T2. r80 rule type x O (counts), then what each type predicts (O's later behaviour; oresund out)")
print("%-14s %5s %5s %5s" % ("O", "eco", "harass", "rush"))
for o in TEAMS:
    rs = [r for r in NO if r["opp"] == o]
    if rs:
        c = {k: sum(1 for r in rs if typ(r) == k) for k in ("eco", "harass", "rush")}
        print("%-14s %5d %5d %5d" % (o, c["eco"], c["harass"], c["rush"]))
print("%-8s %4s %12s %12s %12s %12s %10s" % ("type", "n", "O_hitsCore", "O_hit<=r300", "O_Ti200", "O_won", "O_wonKill"))
for k in ("eco", "harass", "rush"):
    rs = [r for r in NO if typ(r) == k]
    print("%-8s %4d %12s %12s %12s %12s %10s" % (
        k, len(rs), frac([r["onset_r"] is not None for r in rs]),
        frac([r["onset_r"] is not None and r["onset_r"] <= 300 for r in rs]),
        med([r["opp_side"]["ti_coll200"] for r in rs]), frac([not r["won"] for r in rs]),
        frac([(not r["won"]) and r["cond"] == "core_destroyed" for r in rs])))
print("O_hitsCore = O damaged T's core at some round; O_Ti200 = O titanium collected by r200; O_won = T lost.")
print("\n   same, only the rows where T is us (what our bot would have seen)")
for k in ("eco", "harass", "rush"):
    rs = [r for r in NO if typ(r) == k and r["team"] == "us"]
    print("%-8s %4d %12s %12s %12s %12s %10s" % (
        k, len(rs), frac([r["onset_r"] is not None for r in rs]),
        frac([r["onset_r"] is not None and r["onset_r"] <= 300 for r in rs]),
        med([r["opp_side"]["ti_coll200"] for r in rs]), frac([not r["won"] for r in rs]),
        frac([(not r["won"]) and r["cond"] == "core_destroyed" for r in rs])))
print("\n   when O is typed rush/harass/eco by r80: T's win share by T (top-7 + us as T; oresund out)")
print("%-14s %10s %10s %10s" % ("T", "vs eco", "vs harass", "vs rush"))
for t in TEAMS:
    rs = [r for r in NO if r["team"] == t]
    cells = []
    for k in ("eco", "harass", "rush"):
        q = [r for r in rs if typ(r) == k]
        cells.append("%d/%d" % (sum(r["won"] for r in q), len(q)))
    print("%-14s %10s %10s %10s" % (t, *cells))

print("\n== T3. Hitting windows: T as defender (all maps)")
print("%-14s %4s %7s %6s %7s %7s %8s %8s %8s" % ("T(def)", "n", "winFrac", "hit", "onsWin", "onsGrd", "onsTi", "onsPct", "wave15"))
for t in TEAMS:
    rs = [r for r in R if r["team"] == t]
    hit = [r for r in rs if r["onset_r"] is not None]
    print("%-14s %4d %7s %6d %7s %7s %8s %8s %8s" % (
        t, len(rs), med([r["window_frac"] for r in rs]), len(hit), frac([r.get("onset_window") for r in hit]),
        frac([r.get("onset_guard") for r in hit]), med([r.get("onset_ti") for r in hit]),
        med([r.get("onset_ti_pct") for r in hit]), frac([r.get("onset_wave15") for r in hit])))
print("winFrac = median share of rounds r100-r600 with Ti < 70 and no own gunner/sentinel r2<=64 of the core;")
print("onsWin/onsGrd = at the onset T was in that window / had a guard; onsTi = T's Ti at onset; onsPct = share of the")
print("100 rounds before the onset with Ti below the onset Ti (0 = poorest of the last 100 rounds); wave15 = T spent >= 60")
print("net over 3 rounds within the 15 rounds before the onset.  Baseline for wave15 (model): 1-(1-w)^16, w = wave_rounds_frac")
for t in TEAMS:
    rs = [r for r in R if r["team"] == t]
    print("   %-14s baseline wave15 %s" % (t, med([1 - (1 - r["wave_rounds_frac"]) ** 16 for r in rs])))
kills = [r for r in R if r["onset_r"] is not None and not r["won"] and r["cond"] == "core_destroyed"]
surv = [r for r in R if r["onset_r"] is not None and not (not r["won"] and r["cond"] == "core_destroyed")]
print("onset -> core lost: n=%d onsWin %s onsGrd %s onsPct %s | onset survived: n=%d onsWin %s onsGrd %s onsPct %s" % (
    len(kills), frac([r["onset_window"] for r in kills]), frac([r["onset_guard"] for r in kills]),
    med([r["onset_ti_pct"] for r in kills]), len(surv), frac([r["onset_window"] for r in surv]),
    frac([r["onset_guard"] for r in surv]), med([r["onset_ti_pct"] for r in surv])))

print("\n== T4. Reaction: first O gunner/sentinel r2<=100 of T's core -> T's first own turret/spike r2<=100 of own core")
print("%-14s %4s %8s %8s %8s %10s" % ("T", "n", "lat_med", "lat<=10", "never", "lost_kill"))
for t in TEAMS:
    rs = [r for r in R if r["team"] == t and r.get("threat_r") is not None]
    lat = [r.get("answer_lat") for r in rs]
    print("%-14s %4d %8s %8s %8s %10s" % (t, len(rs), med(lat), frac([x is not None and x <= 10 for x in lat]),
                                         frac([x is None for x in lat]),
                                         frac([(not r["won"]) and r["cond"] == "core_destroyed" for r in rs])))

print("\n== T5. Ammo pool use (T as attacker; oresund out)")
print("%-14s %4s %8s %8s %8s %8s %9s %8s %8s" % ("T", "n", "ammoMax", "voltMax", "idle", "ammoEnd", "turMaxAl", "firers", "fireRds"))
for t in TEAMS:
    rs = [r for r in NO if r["team"] == t]
    kr = [r for r in rs if r["won"] and r["cond"] == "core_destroyed"]
    print("%-14s %4d %8s %8s %8s %8s %9s %8s %8s" % (
        t, len(rs), med([r["ammo_max"] for r in rs]), med([r["volt_max"] for r in rs]),
        med([r["idle_ammo_rounds"] for r in rs]), med([r["ammo_end"] for r in rs]), med([r["turret_max_alive"] for r in rs]),
        med([r["core_firers"] for r in kr]), med([r["core_fire_rounds"] for r in kr])))
print("idle = rounds r50+ with ammo >= 100 and no shot; turMaxAl = most own gunners+sentinels alive at once;")
print("firers/fireRds (core-kill wins only) = distinct turret tiles that hit the enemy core / rounds with core fire.")
lose = [r for r in NO if not r["won"] and r["cond"] == "core_destroyed"]
print("core lost (n=%d): T's own ammo at end median %s, Voltium at end %s, share with ammo_end >= 100: %s" % (
    len(lose), med([r["ammo_end"] for r in lose]), med([r["volt_end"] for r in lose]),
    frac([r["ammo_end"] >= 100 for r in lose])))
for t in TEAMS:
    q = [r for r in lose if r["team"] == t]
    if q:
        print("   %-14s n=%2d ammo_end med %s, >=100 %s" % (t, len(q), med([r["ammo_end"] for r in q]),
                                                         frac([r["ammo_end"] >= 100 for r in q])))
