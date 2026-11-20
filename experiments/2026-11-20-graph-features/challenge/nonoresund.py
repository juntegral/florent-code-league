import json, os, sys
from collections import Counter
H = sys.argv[1]
gs = json.load(open(os.path.join(H, "games.json")))["games"]
pg = {g["key"]: json.load(open(os.path.join(H, "per_game", g["key"] + ".json"))) for g in gs}
def r(k, e):
    f = pg[k]["firsts"].get(e); return f["round"] if f else None
def ev(g, e): x = r(g["key"], e); return x is not None and x <= 200
T = [g for g in gs if g["top5"] and g["map"] != "oresund"]
print("top5 non-oresund", len(T), Counter("SS" if g["ss_round"] is not None else g["result"] for g in T))
for e in ("any_cut_spike", "top3_spike", "spike_touch", "spike_any"):
    on = [g for g in T if ev(g, e)]
    print("%-14s fires %d/%d  SS %d oL %d W %d | wins total %d" % (e, len(on), len(T), sum(g["ss_round"] is not None for g in on),
          sum(g["result"] == "loss" and g["ss_round"] is None for g in on), sum(g["result"] == "win" for g in on),
          sum(g["result"] == "win" for g in T)))
print("oresund top5:", Counter("SS" if g["ss_round"] is not None else g["result"] for g in gs if g["top5"] and g["map"] == "oresund"),
      "any_cut fires", sum(ev(g, "any_cut_spike") for g in gs if g["top5"] and g["map"] == "oresund"))
# per-map firing in top5 losses
print("SS by map:", Counter(g["map"] for g in gs if g["ss_round"] is not None))
# wins non-top5 where any spike by r200
print("non-top5 games with spike_any by r200:", sum(ev(g, "spike_any") for g in gs if not g["top5"]), "of", sum(not g["top5"] for g in gs))
# cut_cov rows: fraction of 5-round rows (r<=200) where any cut is spike-covered, SS vs wins top5
for nm, f in (("SS", lambda g: g["ss_round"] is not None), ("W top5", lambda g: g["result"] == "win" and g["top5"])):
    rows = [x for g in gs if f(g) for x in pg[g["key"]]["rows"] if x["r"] <= 200]
    print(nm, "rows<=200", len(rows), "with cut_cov_spike>0", sum(1 for x in rows if x["cut_cov_spike"] > 0))
