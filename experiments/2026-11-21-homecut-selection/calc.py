#!/usr/bin/env python3
"""Numbers for docs/selection-argument-homecut.md. Reads only derived files of experiments/2026-11-21-homecut-why/
(episodes.jsonl, go_home.jsonl: version-5 band combat games, already holdout-filtered there); opens no replay, runs no
game. Rule constants are cited by doc line (docs/florent-docs.md) and register id (rules/register.jsonl).
Usage: python3 -I experiments/2026-11-21-homecut-selection/calc.py"""
import json
import os
import statistics as st
from collections import Counter, defaultdict
from math import ceil, comb

HERE = os.path.dirname(os.path.abspath(__file__))
WHY = os.path.join(HERE, "..", "2026-11-21-homecut-why")
WEAK4 = ("Pantheon", "Big O", "The Flotte Experience", "Lorem Ipsum")

# rule constants
HIT_DMG, HIT_TI = 2, 2            # doc:1016, R-SCALE-03, R-ATK-02
HEAL_HP, HEAL_TI = 4, 1           # doc:1028, R-HEAL-01
HP = {"conveyor": 20, "harvester": 30, "barrier": 30, "spike": 40, "builder": 40}   # doc:1366-1376
COST = {"conveyor": 3, "barrier": 3, "spike": 20, "gunner": 20, "builder": 30}      # doc:1366-1376 (base)
SPIKE_DMG, SPIKE_RELOAD = 12, 4   # doc:1119, R-SPK-01
SCALE_ADD = {"conveyor": 0.01, "barrier": 0.01, "spike": 0.10, "builder": 0.20}     # doc:1334


def need_ti(s, guns=6):           # bots/v4d/strike.py:10-20
    return 1.1 * sum(int(30 * (s + 0.2 * k)) for k in range(min(guns, 4)))


print("== A. rule arithmetic for the new numbers")
for k in (1, 2, 3, 4):
    g = ceil(k * HIT_DMG / HEAL_HP)
    print("  k=%d attackers: healers needed g = ceil(k*%d/%d) = %d; rounds to kill an unhealed conveyor %d, harvester %d"
          % (k, HIT_DMG, HEAL_HP, g, HP["conveyor"] // (k * HIT_DMG), HP["harvester"] // (k * HIT_DMG)))
print("  a healer that arrives after w rounds of k=1 hits finds a conveyor at %s (w = 0..9)"
      % [HP["conveyor"] - HIT_DMG * w for w in range(10)])
for s in (1.0, 2.0, 2.5, 3.0):
    print("  scale %.1f: rebuild one conveyor %.1f Ti vs their kill %d Ti (ratio %.1f); entrance stub %.1f Ti vs their "
          "kill-and-seal %d + 3*s' Ti"
          % (s, COST["conveyor"] * s, HP["conveyor"] // HIT_DMG * HIT_TI, HP["conveyor"] // HIT_DMG * HIT_TI / (COST["conveyor"] * s),
             COST["conveyor"] * s, HP["conveyor"] // HIT_DMG * HIT_TI))
print("  rebuild is cheaper than their kill while scale < %.2f" % (HP["conveyor"] // HIT_DMG * HIT_TI / COST["conveyor"]))
print("  need_ti: scale 2.0 %.1f; +1 spike (+10%%) %.1f (+%.1f); +8 conveyors (+8%%) %.1f (+%.1f)"
      % (need_ti(2.0), need_ti(2.1), need_ti(2.1) - need_ti(2.0), need_ti(2.08), need_ti(2.08) - need_ti(2.0)))
strikes_kill = {k: ceil(HP[k] / SPIKE_DMG) for k in ("conveyor", "harvester", "barrier", "spike", "builder")}
print("  spike strikes to kill:", strikes_kill, "-> rounds after the first strike:",
      {k: (v - 1) * SPIKE_RELOAD for k, v in strikes_kill.items()})
print("  spike duel: per %d rounds theirs deals %d to ours; one healer adds %d -> net %+d (ours holds); "
      "ours kills theirs at strike %d = %d rounds after the first"
      % (SPIKE_RELOAD, SPIKE_DMG, HEAL_HP * SPIKE_RELOAD, HEAL_HP * SPIKE_RELOAD - SPIKE_DMG, strikes_kill["spike"],
         (strikes_kill["spike"] - 1) * SPIKE_RELOAD))
print("  bot standing on a line tile in spike reach (R-SPK-03) with one healer beside it: bot %+d per %d rounds, "
      "building untouched; cost 2 builders per shielded tile" % (HEAL_HP * SPIKE_RELOAD - SPIKE_DMG, SPIKE_RELOAD))
print("  a barrier is placed in 1 action (1 round, R-ACT-01): rounds between first sight on the tile and the block = 0")

eps = [json.loads(l) for l in open(os.path.join(WHY, "episodes.jsonl"))]
go = [json.loads(l) for l in open(os.path.join(WHY, "go_home.jsonl"))]
meta = {}
for e in eps:
    meta[e["gid"]] = (e["opponent"], e["won"])
print("\n== B. episodes.jsonl: %d episodes in %d games; go_home.jsonl: %d games" % (len(eps), len(meta), len(go)))
# games per opponent group come from go_home.jsonl where it has the opponent (games with a departure) + episodes
opp = dict((g["gid"], (g["opponent"], g["won"])) for g in go if "opponent" in g)
opp.update(meta)
w4 = [g for g, (o, w) in opp.items() if o in WEAK4]
ot = [g for g, (o, w) in opp.items() if o not in WEAK4]
print("  games with a known opponent (an episode or a departure): weak four %d, 5m + Leviathan %d  [games with neither "
      "are not in this count; the why-report has 120 and 60]" % (len(w4), len(ot)))


def reach(e):
    """our nearest builder can stand beside the tile and heal before an unhealed kill at the observed k (rule)."""
    k = max(1, e.get("max_per_round") or 1)
    return e["walk"] is not None and e["walk"] + 1 <= HP[e["kind"] if e["kind"] in HP else "conveyor"] // (k * HIT_DMG)


for name, grp in (("weak four", WEAK4), ("5m + Leviathan", None)):
    hit = [e for e in eps if e["type"] == "HIT" and ((e["opponent"] in WEAK4) == (grp is not None))]
    byg = defaultdict(list)
    for e in hit:
        byg[e["gid"]].append(e)
    n1 = [e for e in hit if (e.get("max_per_round") or 1) == 1]
    r1 = [e for e in n1 if reach(e)]
    print("  -- HIT, %s: %d episodes in %d games (per game median %s)" % (name, len(hit), len(byg),
          st.median([len(v) for v in byg.values()]) if byg else None))
    print("     most attackers in one round: %s" % sorted(Counter(e.get("max_per_round") or 1 for e in hit).items()))
    print("     k=1 episodes %d: reachable by rule (walk+1 <= hp/2) %d; of the reachable: healed %d, killed %d; "
          "walk median %s" % (len(n1), len(r1), sum(1 for e in r1 if e["heals"] > 0), sum(1 for e in r1 if e["killed"]),
                              st.median([e["walk"] for e in r1]) if r1 else None))
    gr = [g for g, v in byg.items() if any(reach(e) and (e.get("max_per_round") or 1) == 1 for e in v)]
    gh = [g for g, v in byg.items() if any(e["heals"] > 0 for e in v)]
    gk = [g for g, v in byg.items() if any(e["killed"] and reach(e) and (e.get("max_per_round") or 1) == 1 for e in v)]
    print("     games with >= 1 reachable k=1 episode %d; games with a heal on a hit tile %d; games where a reachable "
          "k=1 tile was killed %d" % (len(gr), len(gh), len(gk)))
    print("     sensing at the first hit: core sees the tile %d, a builder sees it %d, either %d, of %d"
          % (sum(1 for e in hit if e.get("core_sees")), sum(1 for e in hit if e.get("builder_sees_first")),
             sum(1 for e in hit if e.get("core_sees") or e.get("builder_sees_first")), len(hit)))
    print("     reachable k=1 episodes by sensing: core or builder sees %d of %d"
          % (sum(1 for e in r1 if e.get("core_sees") or e.get("builder_sees_first")), len(r1)))
    sc = [e["our_scale"] for e in hit if e.get("our_scale")]
    print("     our scale at the first hit: median %.2f, p90 %.2f, max %.2f; share below 6.67: %d of %d"
          % (st.median(sc), sorted(sc)[int(0.9 * len(sc))], max(sc), sum(1 for x in sc if x < 20 / 3), len(sc)))
    print("     distance of the hit tile to our core block: median %s, <= 6 (core vision r2 36) %d of %d"
          % (st.median([e["d_core"] for e in hit]), sum(1 for e in hit if e["d_core"] <= 6), len(hit)))
    sp = [e for e in eps if e["type"] == "SPIKE" and ((e["opponent"] in WEAK4) == (grp is not None))]
    if sp:
        print("  -- SPIKE, %s: %d in %d games; walk <= 4 %d; rounds to the first loss median %s; our Ti >= 2 spikes at "
              "our scale (20*s + 20*(s+0.1)) %d" % (name, len(sp), len(set(e["gid"] for e in sp)),
              sum(1 for e in sp if e["walk"] is not None and e["walk"] <= 4),
              st.median([e["time_avail"] for e in sp if e.get("time_avail") is not None]),
              sum(1 for e in sp if e["our_ti"] >= 20 * e["our_scale"])))
    ba = [e for e in eps if e["type"] == "BARRIER" and ((e["opponent"] in WEAK4) == (grp is not None))]
    if ba:
        print("  -- BARRIER, %s: %d games; first barrier round median %s (p25 %s); entrance tiles held at most: median %s; "
              "first barrier before our stock60 %d" % (name, len(ba), st.median([e["first"] for e in ba]),
              sorted(e["first"] for e in ba)[len(ba) // 4], st.median([e["entrance_max"] for e in ba]),
              sum(1 for e in ba if e["milestones"].get("stock60") is None or e["first"] < e["milestones"]["stock60"])))

print("\n== C. departures (go_home.jsonl, first departure of a game)")
rows = [(g, g["deps"][0]) for g in go if g.get("deps")]
for cls in ("INTACT", "PRESSED", "CUT"):
    for name, sel in (("weak four", lambda o: o in WEAK4), ("5m + Leviathan", lambda o: o not in WEAK4)):
        d = [(g, x) for g, x in rows if x["class"] == cls and sel(g["opponent"])]
        hi = [(g, x) for g, x in d if x["stock"] >= 140]
        lo = [(g, x) for g, x in d if x["stock"] < 140]
        print("  %-8s %-15s n %2d | stock >= 140 at departure: n %2d, PLACE %2d, won %2d | stock < 140: n %2d, PLACE %2d, "
              "won %2d | enemy builder within 4 of our core %2d" % (cls, name, len(d), len(hi), sum(1 for g, x in hi if x["place"]),
              sum(1 for g, x in hi if g["won"]), len(lo), sum(1 for g, x in lo if x["place"]), sum(1 for g, x in lo if g["won"]),
              sum(1 for g, x in d if x["enemy_near"] > 0)))
print("  income-estimate lag (bots/v4d/core_unit.py:266, EMA 0.05): share left after k rounds:",
      {k: round(0.95 ** k, 2) for k in (5, 10, 20, 30)})

print("\n== D. can the scene be seen in a few games (binomial, per game; baseline shares from B)")


def atleast(m, n, p):
    return sum(comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(m, n + 1))


hit4 = [e for e in eps if e["type"] == "HIT" and e["opponent"] in WEAK4]
byg = defaultdict(list)
for e in hit4:
    byg[e["gid"]].append(e)
NG = 120                                  # weak-four combat games (why-report; 4 opponents x 6 combat maps x 5 passes)
p_opp = sum(1 for v in byg.values() if any(reach(e) and (e.get("max_per_round") or 1) == 1 for e in v)) / NG
p_heal0 = sum(1 for v in byg.values() if any(e["heals"] > 0 for e in v)) / NG
print("  share of weak-four games with a reachable k=1 HIT episode: %.3f; with a heal on a hit tile today: %.3f" % (p_opp, p_heal0))
for n in (4, 6, 8):
    print("  n=%d weak-four games: P(>= 3 games offer the scene) = %.3f; P(>= 3 games show a heal | today's share) = %.4f"
          % (n, atleast(3, n, p_opp), atleast(3, n, p_heal0)))
# game-level scene for line.heal: at least half of the game's reachable, sensed k=1 episodes are healed / survive
def sensed(e):
    return bool(e.get("core_sees") or e.get("builder_sees_first"))


gs = {}
for g, v in byg.items():
    c = [e for e in v if reach(e) and (e.get("max_per_round") or 1) == 1 and sensed(e)]
    if c:
        gs[g] = (sum(1 for e in c if e["heals"] > 0) / len(c), sum(1 for e in c if not e["killed"]) / len(c), len(c))
p_sc = len(gs) / NG
p_h = sum(1 for a, b, n in gs.values() if a >= 0.5) / max(1, len(gs))
p_s = sum(1 for a, b, n in gs.values() if b >= 0.5) / max(1, len(gs))
print("  weak-four games with a reachable, sensed k=1 episode: %d of %d (%.3f), such episodes per game median %s"
      % (len(gs), NG, p_sc, st.median([n for a, b, n in gs.values()])))
print("  of those games today: >= half of such episodes healed %d (%.3f); >= half of such tiles alive at the episode end %d (%.3f)"
      % (sum(1 for a, b, n in gs.values() if a >= 0.5), p_h, sum(1 for a, b, n in gs.values() if b >= 0.5), p_s))
for n in (6,):
    print("  n=%d such games: P(>= 4 games 'half healed' | today) = %.5f, P(<= 1 | today) = %.3f; "
          "P(>= 4 games 'half alive' | today) = %.4f, P(<= 1 | today) = %.3f"
          % (n, atleast(4, n, p_h), 1 - atleast(2, n, p_h), atleast(4, n, p_s), 1 - atleast(2, n, p_s)))
    for p1 in (0.6, 0.8):
        print("     if the true per-game share were %.1f: P(>= 4 of %d) = %.3f, P(<= 1) = %.3f" % (p1, n, atleast(4, n, p1), 1 - atleast(2, n, p1)))
sp_g = len(set(e["gid"] for e in eps if e["type"] == "SPIKE" and e["opponent"] in ("Pantheon", "The Flotte Experience")))
ba_g = len(set(e["gid"] for e in eps if e["type"] == "BARRIER" and e["opponent"] in ("Pantheon", "Lorem Ipsum", "Big O")))
print("  spike beside our line: Pantheon + Flotte games %d of 60 -> P(>= 2 of 4 games) = %.3f" % (sp_g, atleast(2, 4, sp_g / 60)))
print("  barrier on our ring: Pantheon + Lorem + Big O games %d of 90 -> P(>= 2 of 4 games) = %.3f" % (ba_g, atleast(2, 4, ba_g / 90)))
dep = [x for g, x in rows if g["opponent"] in WEAK4 and x["class"] != "INTACT"]
print("  first departure with the home PRESSED or CUT: weak-four games %d of %d -> P(>= 2 of 8 games) = %.3f"
      % (len(dep), NG, atleast(2, 8, len(dep) / NG)))

print("\n== E. checks for the refutation rounds (weak-four HIT episodes)")
for L in (0, 1, 2, 3):
    c = [e for e in hit4 if e["walk"] is not None
         and e["walk"] + 1 + L <= HP[e["kind"] if e["kind"] in HP else "conveyor"] // (max(1, e.get("max_per_round") or 1) * HIT_DMG)]
    print("  alert latency %d rounds (store writes show one round later, R-STORE-03): reachable %d of %d episodes; of the killed %d of %d"
          % (L, len(c), len(hit4), sum(1 for e in c if e["killed"]), sum(1 for e in hit4 if e["killed"])))
ov = 0
tot = 0
mx = Counter()
for g, v in byg.items():
    iv = sorted((e["first"], e["first"] + max(0, (e.get("span") or 1) - 1)) for e in v)
    m = 0
    for i, (a, b) in enumerate(iv):
        n = sum(1 for (c, d) in iv if c <= b and a <= d)
        m = max(m, n)
        tot += 1
        ov += 1 if n > 1 else 0
    mx[min(m, 4)] += 1
print("  episodes that overlap another HIT episode of the same game in time: %d of %d; most tiles under attack at once per "
      "game (4 = 4+): %s" % (ov, tot, sorted(mx.items())))
ph = Counter(e["phase"] for e in hit4)
print("  our strike phase at the first hit (0 PREP, 1 GO, 2 PLACE, 3 FIRE):", sorted(ph.items()))
nb = Counter(min(e["our_builders"], 6) for e in hit4)
print("  our builders alive at the first hit:", sorted(nb.items()))

print("\n== F. baselines for the other scenes (weak four)")
cg = defaultdict(list)
for e in hit4:
    if e["killed"] and e.get("loss") and (e["loss"].get("drop") or 0) > 0:
        cg[e["gid"]].append(e["loss"].get("restore") is not None)
p_u = sum(1 for v in cg.values() if any(v)) / max(1, len(cg))
print("  games with a cutting HIT kill: %d; with >= 1 of those cuts undone before FIRE/end: %d (%.3f); "
      "P(>= 4 of 6 | today) = %.3f, P(<= 1 of 6 | today) = %.3f" % (len(cg), sum(1 for v in cg.values() if any(v)), p_u,
                                                                     atleast(4, 6, p_u), 1 - atleast(2, 6, p_u)))
ba = [e for e in eps if e["type"] == "BARRIER" and e["opponent"] in ("Pantheon", "Lorem Ipsum", "Big O")]
em = Counter(min(e["entrance_max"], 8) for e in ba)
p3 = sum(1 for e in ba if e["entrance_max"] <= 3) / len(ba)
p6 = sum(1 for e in ba if e["entrance_max"] >= 6) / len(ba)
print("  ring games (Pantheon, Lorem, Big O) %d: most entrance tiles held at once %s; share <= 3: %.3f, >= 6: %.3f; "
      "P(>= 3 of 4 games <= 3 | today) = %.3f; P(>= 2 of 4 games >= 6 | today) = %.3f"
      % (len(ba), sorted(em.items()), p3, p6, atleast(3, 4, p3), atleast(2, 4, p6)))
d4 = [x for g, x in rows if g["opponent"] in WEAK4 and x["class"] != "INTACT"]
dall = [x for g, x in rows if x["class"] != "INTACT"]
for name, d in (("weak four", d4), ("all six", dall)):
    pl = sum(1 for x in d if x["conn_d30"] < 0) / len(d)
    print("  first departures with the home PRESSED or CUT, %s: %d; conn lower 30 rounds later %d (%.3f); line kill in the next "
          "30 rounds %d; P(<= 1 of 4 lower | today) = %.3f; P(>= 3 of 4 lower | today) = %.3f"
          % (name, len(d), sum(1 for x in d if x["conn_d30"] < 0), pl, sum(1 for x in d if x["kills_after30"] > 0),
             1 - atleast(2, 4, pl), atleast(3, 4, pl)))
lo = [(g, x) for g, x in rows if g["opponent"] in WEAK4 and x["class"] != "INTACT" and x["stock"] < 140]
print("  of those (weak four) with stock < 140 at departure: %d, PLACE %d, won %d"
      % (len(lo), sum(1 for g, x in lo if x["place"]), sum(1 for g, x in lo if g["won"])))
sp = [e for e in eps if e["type"] == "SPIKE" and e["opponent"] in WEAK4]
rm = [e for e in sp if e.get("spike_removed") is not None]
print("  enemy spikes beside our line %d: removed before FIRE/end %d; rounds from placement to removal median %s; "
      "removed within 20 rounds %d" % (len(sp), len(rm), st.median([e["spike_removed"] - e["first"] for e in rm]) if rm else None,
                                       sum(1 for e in rm if e["spike_removed"] - e["first"] <= 20)))
