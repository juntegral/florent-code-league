"""Angle A (증거): counts over our v12 losses and their tags, with wins from ops/features as the comparison.
Usage: python3 -I experiments/2026-11-25-hypotheses/angle_a.py"""
import collections
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import losses, our_games, pct, median, curve_at, header  # noqa: E402

header(sys.argv)
L, dropL = losses()
G, dropG = our_games()
W = [g for g in G if g["won"]]
LG = [g for g in G if not g["won"]]
print("tagged losses", len(L), "dropped", dict(dropL))
print("feature games", len(G), "wins", len(W), "losses", len(LG), "dropped", dict(dropG))
tags = collections.Counter(t for r in L for t in set(r["tagset"]))
print("any-tag", tags.most_common())

# A1 LATE_TITANIUM: how close are the titanium losses at r1000?
print("\n== A1 LATE_TITANIUM closeness (our / their titanium collected at the end)")
lt = [r for r in L if "LATE_TITANIUM" in r["tagset"]]
rat = []
for r in lt:
    s = r["metrics"]["sides"]
    a, b = s["us"]["ti_collected_final"], s["them"]["ti_collected_final"]
    rat.append(a / b if b else None)
bk = collections.Counter()
for x in rat:
    bk[">=0.9" if x >= 0.9 else "0.8-0.9" if x >= 0.8 else "0.5-0.8" if x >= 0.5 else "<0.5"] += 1
print("LATE_TITANIUM losses", len(lt), "ratio buckets", dict(bk), "median ratio %.2f" % median(rat))
wt = [g for g in W if g["wc"] == "titanium_collected"]
wr = [g["us"]["collected_final"] / g["them"]["collected_final"] for g in wt if g["them"]["collected_final"]]
print("titanium wins", len(wt), "median our/their ratio %.2f" % median(wr), "wins with ratio < 1.25:", sum(1 for x in wr if x < 1.25))
print("titanium-race games total (win+loss) with |ratio-1| < 0.1:",
      sum(1 for x in rat if x >= 0.9) + sum(1 for x in wr if x < 1.1), "of", len(lt) + len(wt))

# A2 SPIKE_STRANGLE: spike kills by r200, and the loss rate when the opponent opens with a spike
print("\n== A2 SPIKE_STRANGLE")
ss = [r for r in L if "SPIKE_STRANGLE" in r["tagset"]]
k200 = []
for r in L:
    ks = [x for x in (r["metrics"]["sides"]["us"].get("spike_kill_rounds") or []) if x <= 200]
    k200.append(len(ks))
print("losses with >=3 of our builders/harvesters/conveyors killed by spikes by r200:", pct(sum(1 for x in k200 if x >= 3), len(L)))
kinds = collections.Counter()
for r in L:
    for k, v in r["metrics"]["sides"]["us"]["killed_by_spike"].items():
        kinds[k] += v
print("spike kills of ours by kind over all tagged losses (whole game):", dict(kinds))
print("SPIKE_STRANGLE losses", len(ss), "of which also LATE_TITANIUM", sum(1 for r in ss if "LATE_TITANIUM" in r["tagset"]),
      "CORE_RUSHED", sum(1 for r in ss if "CORE_RUSHED" in r["tagset"]))
early = lambda g: g["them"].get("first_turret_kind") == "spike" and (g["them"].get("first_turret_round") or 999) <= 60  # noqa: E731
e1 = [g for g in G if early(g)]
e0 = [g for g in G if not early(g)]
print("opponent's first turret is a spike by r60: games", len(e1), "our wins", pct(sum(g["won"] for g in e1), len(e1)),
      "| other games", len(e0), "our wins", pct(sum(g["won"] for g in e0), len(e0)))
sb = lambda g: (g["them"].get("spikes_built") or 0)  # noqa: E731
print("median enemy spikes built: in our wins", median([sb(g) for g in W]), "in our losses", median([sb(g) for g in LG]))

# A3 NO_STRIKE: where does the strike stop, what did the Voltium cost, do our wins need the strike?
print("\n== A3 NO_STRIKE")
ph = collections.Counter()
for r in L:
    st = r["metrics"].get("strike")
    ph["none" if not st else st.get("max_phase")] += 1
print("strike max phase over tagged losses (0 PREP,1 GO,2 PLACE,3 FIRE):", dict(ph))
ns = [r for r in L if "NO_STRIKE" in r["tagset"]]
v200 = [r["metrics"]["sides"]["us"]["volt_collected"].get("200") for r in ns]
t200 = [r["metrics"]["sides"]["us"]["ti_collected"].get("200") for r in ns]
print("NO_STRIKE losses", len(ns), "median our Voltium collected by r200", median(v200), "median our Ti collected by r200", median(t200))
sen = lambda g: (g["us"].get("built") or {}).get("sentinel", 0) > 0  # noqa: E731
print("our wins with a sentinel built:", pct(sum(1 for g in W if sen(g)), len(W)),
      "| our losses with a sentinel built:", pct(sum(1 for g in LG if sen(g)), len(LG)))
print("our wins by condition:", dict(collections.Counter(g["wc"] for g in W)))
print("median our Voltium collected (whole game): wins", median([g["us"].get("voltium_collected") for g in W]),
      "losses", median([g["us"].get("voltium_collected") for g in LG]))
print("median our Ti collected by r200: wins", median([curve_at(g["us"]["collected_curve"], 200) for g in W]),
      "losses", median([curve_at(g["us"]["collected_curve"], 200) for g in LG]))

# A4 CORE_RUSHED: what hits the core first, and how long from first hit to death
print("\n== A4 core destroyed losses: first hit by, rounds from first hit to end")
cd = [r for r in L if r.get("win_condition") == "core_destroyed"]
by = collections.Counter((r["metrics"]["sides"]["us"].get("core_first_hit") or {}).get("by") for r in cd)
gap = [r["metrics"]["end_round"] - r["metrics"]["sides"]["us"]["core_first_hit"]["round"] for r in cd if r["metrics"]["sides"]["us"].get("core_first_hit")]
print("core_destroyed losses", len(cd), "first hit by", dict(by))
print("rounds first hit -> end: median", median(gap), "<=20:", sum(1 for x in gap if x <= 20), "21-60:", sum(1 for x in gap if 20 < x <= 60),
      ">60:", sum(1 for x in gap if x > 60))
cr = [r for r in L if "CORE_RUSHED" in r["tagset"]]
print("CORE_RUSHED", len(cr), "first hit by", dict(collections.Counter((r["metrics"]["sides"]["us"].get("core_first_hit") or {}).get("by") for r in cr)))

# A5 STRIKE_FAILED: how close the failed strikes came
print("\n== A5 STRIKE_FAILED: enemy core HP minimum")
sf = [r for r in L if "STRIKE_FAILED" in r["tagset"]]
hp = [r["metrics"]["sides"]["them"]["core_hp_min"] for r in sf]
print("STRIKE_FAILED", len(sf), "enemy core min HP sorted", sorted(hp), "<=100:", sum(1 for x in hp if x <= 100))
