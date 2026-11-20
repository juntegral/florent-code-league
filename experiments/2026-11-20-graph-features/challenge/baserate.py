import json, os, sys, statistics as St
H = sys.argv[1]
gs = json.load(open(os.path.join(H, "games.json")))["games"]
pg = {g["key"]: json.load(open(os.path.join(H, "per_game", g["key"] + ".json"))) for g in gs}
def r(k, e):
    if e.startswith("spike_kill"): return pg[k]["numeric"][e]
    f = pg[k]["firsts"].get(e); return f["round"] if f else None
def ev(g, e, h=200):
    x = r(g["key"], e); return x is not None and x <= h
grp = {"SS": lambda g: g["ss_round"] is not None, "oL": lambda g: g["result"] == "loss" and g["ss_round"] is None,
       "W": lambda g: g["result"] == "win"}
T5 = [g for g in gs if g["top5"]]
print("top5 games", len(T5), {k: sum(1 for g in T5 if f(g)) for k, f in grp.items()})
base = sum(1 for g in T5 if g["result"] == "loss") / len(T5)
print("base P(loss|top5) %.3f  P(SS|top5) %.3f" % (base, sum(1 for g in T5 if g["ss_round"] is not None) / len(T5)))
for e in ("top3_spike", "any_cut_spike", "spike_touch", "spike_cheb4", "spike_any", "share_below_0.4", "conn_drop2"):
    on = [g for g in T5 if ev(g, e)]; off = [g for g in T5 if not ev(g, e)]
    pl = sum(g["result"] == "loss" for g in on) / len(on) if on else None
    po = sum(g["result"] == "loss" for g in off) / len(off) if off else None
    ps = sum(g["ss_round"] is not None for g in on) / len(on) if on else None
    print("%-16s fires %3d/%d (%.2f) | P(L|ev) %.3f P(L|no ev) %s | P(SS|ev) %.3f | SS %d oL %d W %d" % (
        e, len(on), len(T5), len(on) / len(T5), pl, "%.3f" % po if po is not None else None, ps,
        sum(grp["SS"](g) for g in on), sum(grp["oL"](g) for g in on), sum(grp["W"](g) for g in on)))
# graph vs positional: within top5 games where spike_touch fires by r200
print("conditional on spike_touch by r200 (top5):")
tt = [g for g in T5 if ev(g, "spike_touch")]
for e in ("any_cut_spike", "top3_spike"):
    on = [g for g in tt if ev(g, e)]; off = [g for g in tt if not ev(g, e)]
    def c(xs): return {k: sum(1 for g in xs if f(g)) for k, f in grp.items()}
    print("  %-14s on %s off %s" % (e, c(on), c(off)))
# subset check: any_cut_spike never earlier than spike_touch
bad = [g["key"] for g in gs if r(g["key"], "any_cut_spike") is not None and (r(g["key"], "spike_touch") is None or r(g["key"], "any_cut_spike") < r(g["key"], "spike_touch"))]
print("any_cut_spike earlier than spike_touch or without it:", len(bad))
same = sum(1 for g in gs if r(g["key"], "any_cut_spike") is not None and r(g["key"], "any_cut_spike") == r(g["key"], "spike_touch"))
print("any_cut_spike == spike_touch round:", same, "of", sum(1 for g in gs if r(g["key"], "any_cut_spike") is not None))
# lead decomposition in SS games
d1 = [r(g["key"], "spike_kill1") - r(g["key"], "spike_touch") for g in gs if g["ss_round"] is not None]
d2 = [r(g["key"], "spike_touch") - r(g["key"], "spike_any") for g in gs if g["ss_round"] is not None]
d3 = [g["ss_round"] - r(g["key"], "spike_kill1") for g in gs if g["ss_round"] is not None]
from collections import Counter
print("SS: first spike kill - spike_touch:", Counter(d1).most_common(8))
print("SS: spike_touch - spike_any:", Counter(d2).most_common(6), "median", St.median(d2))
print("SS: tag round - first spike kill:", Counter(d3).most_common(6))
# any_cut_spike before tag but no earlier than 4 rounds
L = [g["ss_round"] - r(g["key"], "any_cut_spike") for g in gs if g["ss_round"] is not None and r(g["key"], "any_cut_spike") is not None]
print("SS lead any_cut_spike: >=10:", sum(1 for x in L if x >= 10), " 1-9:", sum(1 for x in L if 1 <= x <= 9), " <=0:", sum(1 for x in L if x <= 0))
# opponents in SS
print("SS opponents:", Counter(g["opp_name"] for g in gs if g["ss_round"] is not None))
print("top5 wins by opponent:", Counter(g["opp_name"] for g in T5 if g["result"] == "win"))
print("top5 wins by map:", Counter(g["map"] for g in T5 if g["result"] == "win"))
