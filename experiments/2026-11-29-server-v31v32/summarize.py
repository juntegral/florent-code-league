"""Tables from rows.jsonl (facts only).  python3 -I summarize.py > tables.md"""
import json, os, sys
from collections import Counter, defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
rows = [json.loads(l) for l in open(os.path.join(HERE, "rows.jsonl"))]
rows = [r for r in rows if "error" not in r]
NAME = {"EMPEROR Tung": "Fable Maximus(EMPEROR)", "Fable Maximus": "Fable Maximus(EMPEROR)"}
for r in rows:
    r["opp"] = NAME.get(r["opp"], r["opp"])
def sm(rs, k): return sum(r[k] for r in rs)
def dsum(rs, k):
    c = Counter()
    for r in rs:
        c.update(r[k])
    return c
def fmt(c): return " ".join("%s %d" % (k, v) for k, v in sorted(c.items(), key=lambda x: -x[1])) or "-"
def line(rs):
    n = len(rs)
    if not n: return None
    w = sum(1 for r in rs if r["result"] == 1.0); t = sum(1 for r in rs if r["result"] == 0.5)
    r150 = [r for r in rs if r["c150"] is not None]
    cut = [r for r in rs if r["first_cut_r"] is not None]
    return {"n": n, "win": "%d/%d" % (w, n), "tie": t,
            "cond": fmt(Counter(r["cond"] for r in rs)),
            "n150": len(r150), "c150": "%.2f" % (sum(r["c150"] for r in r150) / max(1, len(r150))),
            "c150opp": "%.2f" % (sum(r["c150_opp"] for r in r150) / max(1, len(r150))),
            "c150zero": sum(1 for r in r150 if r["c150"] == 0),
            "cut": "%d/%d" % (len([r for r in cut if r["c150"] is not None]), len(r150)), "cutcause": fmt(Counter(r["first_cut_cause"] for r in cut)),
            "cutr": sorted(r["first_cut_r"] for r in cut)[len(cut) // 2] if cut else "-",
            "hk": fmt(dsum(rs, "harv_killed150")), "bk": fmt(dsum(rs, "our_builders_killed150")),
            "hb": sm(rs, "ti_harv_built150"),
            "raid": "%d (<=150: %d) in %d games" % (sm(rs, "raid_spikes"), sm(rs, "raid_spikes150"), sum(1 for r in rs if r["raid_spikes"])),
            "raidk": sm(rs, "raid_bldg_killed_b9"), "quick": sm(rs, "raider_died_le3_after_spike"), "spdead": sm(rs, "raid_spikes_died_le3"),
            "mines": "%d (<=150: %d) in %d games" % (sm(rs, "mines"), sm(rs, "mines150"), sum(1 for r in rs if r["mines"])),
            "k1k": sm(rs, "K1_enemy_builders_killed"), "k1g": sum(1 for r in rs if r["K1_enemy_builders_killed"]), "ownm": sm(rs, "mine_deaths_own_by_own_mines"),
            "k2": "%d (<=150: %d)" % (sm(rs, "K2_relinks_proxy"), sm(rs, "K2_relinks150_proxy")), "lost": sm(rs, "our_belts_lost_enemy"),
            "thr": "%d (<=150: %d)" % (sm(rs, "our_builders_thrown"), sm(rs, "our_builders_thrown150")), "thrm": sm(rs, "C3_thrown_onto_mines_dead"),
            "ours_thr": sm(rs, "opp_builders_thrown"), "lau": "%d / %d" % (sm(rs, "our_launchers"), sm(rs, "opp_launchers")), "tle": sm(rs, "tle")}
LAB = [("n", "games"), ("win", "wins"), ("cond", "win condition"), ("n150", "games reaching r150"), ("c150", "mean connected Ti harv at r150 (ours)"),
       ("c150opp", "same, opponent"), ("c150zero", "games with ours = 0 at r150"), ("cut", "games with a first chain cut <= r150 / games reaching r150"),
       ("cutr", "median round of first cut"), ("cutcause", "first-cut cause"), ("hb", "Ti harvesters built by r150"), ("hk", "our Ti harvesters killed <= r150, by cause"),
       ("bk", "our builders killed <= r150, by cause"), ("raid", "forward spikes (C1 raid; > 6 from our core)"), ("raidk", "enemy buildings killed by those spikes by b+9"),
       ("quick", "spike-placing builder died <= 3 rounds later"), ("spdead", "forward spike died <= 3 rounds"), ("mines", "K1 mines laid"),
       ("k1k", "enemy builders killed by our mines"), ("k1g", "games with >= 1 such kill"), ("ownm", "our builders hit by our own mines"),
       ("k2", "K2 relinks (belt re-placed on a tile lost to the enemy; proxy)"), ("lost", "our belts lost to non-self causes"),
       ("thr", "our builders thrown (jump > 1 step)"), ("thrm", "our builders thrown and killed by an enemy mine"), ("ours_thr", "enemy builders thrown (by their own launchers)"),
       ("lau", "launchers built: ours / enemy"), ("tle", "our timed-out turns")]
def table(cols):
    print("| item | " + " | ".join(c[0] for c in cols) + " |")
    print("|---|" + "---|" * len(cols))
    for k, lab in LAB:
        print("| %s | " % lab + " | ".join(str(c[1][k]) if c[1] else "-" for c in cols) + " |")
print("## 1. Per version, all games\n")
vs = [20, 29, 30, 31, 32]
table([("v%d" % v, line([r for r in rows if r["version"] == v])) for v in vs])
O31 = {r["opp"] for r in rows if r["version"] == 31}
O32 = {r["opp"] for r in rows if r["version"] == 32}
print("\n## 2. Same opponents: v31 and its 5 opponents (%s)\n" % ", ".join(sorted(O31)))
table([("v20", line([r for r in rows if r["version"] == 20 and r["opp"] in O31])), ("v29", line([r for r in rows if r["version"] == 29 and r["opp"] in O31])),
       ("v31", line([r for r in rows if r["version"] == 31]))])
print("\n## 3. Same opponents: v32 and its 5 opponents (%s)\n" % ", ".join(sorted(O32)))
table([("v20", line([r for r in rows if r["version"] == 20 and r["opp"] in O32])), ("v29", line([r for r in rows if r["version"] == 29 and r["opp"] in O32])),
       ("v32", line([r for r in rows if r["version"] == 32]))])
print("\n## 4. Per opponent (v20 / v29 / v31 or v32): n, wins, c150, first cut / reaching r150, raid kills, forward spikes, K1 kills, K2 relinks, thrown, thrown-dead\n")
print("| opponent | arm | n | wins | c150 ours / opp | cut | raid spikes / bldg kills | K1 mines / kills | K2 relinks | thrown / dead on mines | our builders killed <=150 |")
print("|---|---|---|---|---|---|---|---|---|---|---|")
for o in sorted({r["opp"] for r in rows if r["version"] in (31, 32)}):
    for v in (20, 29, 31, 32):
        rs = [r for r in rows if r["opp"] == o and r["version"] == v]
        if not rs: continue
        L = line(rs)
        print("| %s | v%d | %d | %s | %s / %s | %s | %d / %d | %d / %d | %d | %d / %d | %s |" % (o, v, L["n"], L["win"], L["c150"], L["c150opp"], L["cut"], sm(rs, "raid_spikes"), L["raidk"], sm(rs, "mines"), L["k1k"],
              sm(rs, "K2_relinks_proxy"), sum(r["our_builders_thrown"] for r in rs), L["thrm"], L["bk"]))
print("\n## 5. v30 per opponent\n")
print("| opponent | n | wins | c150 ours / opp | cut | raid spikes / kills | K1 mines / kills | K2 | thrown / dead |")
print("|---|---|---|---|---|---|---|---|---|")
for o in sorted({r["opp"] for r in rows if r["version"] == 30}):
    rs = [r for r in rows if r["opp"] == o and r["version"] == 30]; L = line(rs)
    print("| %s | %d | %s | %s / %s | %s | %d / %d | %d / %d | %d | %d / %d |" % (o, L["n"], L["win"], L["c150"], L["c150opp"], L["cut"], sm(rs, "raid_spikes"), L["raidk"], sm(rs, "mines"), L["k1k"], sm(rs, "K2_relinks_proxy"), sum(r["our_builders_thrown"] for r in rs), L["thrm"]))
print("\n## 6. Defect scan (per game flags; v31/v32 listed, v20/v30 counts for scale)\n")
def flags(r):
    f = []
    if r["raider_died_le3_after_spike"]: f.append("raider died <=3r after spike x%d" % r["raider_died_le3_after_spike"])
    if r["raid_spikes_died_le3"]: f.append("forward spike died <=3r x%d" % r["raid_spikes_died_le3"])
    if r["mine_deaths_own_by_own_mines"]: f.append("own builder hit by own mine x%d" % r["mine_deaths_own_by_own_mines"])
    if r["our_builders_thrown"] >= 3: f.append("thrown x%d" % r["our_builders_thrown"])
    if r["C3_thrown_onto_mines_dead"]: f.append("thrown+mine-dead x%d" % r["C3_thrown_onto_mines_dead"])
    if sum(r["our_builders_killed150"].values()) >= 4: f.append("builders killed<=150 x%d" % sum(r["our_builders_killed150"].values()))
    if r["c150"] == 0 and r["ti_harv_built150"] >= 3: f.append("0 connected at r150 with %d Ti harv built" % r["ti_harv_built150"])
    if r["tle"]: f.append("TLE x%d" % r["tle"])
    return f
cnt = defaultdict(Counter)
for r in rows:
    for f in flags(r):
        cnt[r["version"]][f.split(" x")[0]] += 1
    cnt[r["version"]]["_games"] += 1
for v in vs: print("- v%d: %s" % (v, dict(cnt[v])))
print()
for r in rows:
    if r["version"] in (31, 32) and flags(r):
        print("- v%d %s %s seat %s r%d %s: %s" % (r["version"], r["opp"], r["map"], r["seat"], r["rounds"], "win" if r["result"] == 1 else "loss", "; ".join(flags(r))))
