"""Extra listings for report.md: wins with a cut under spike cover, the AD dovre drops, top-five stratum of other losses.
Usage: python3 -I experiments/2026-11-20-graph-features/extra.py"""
import json, os
H = os.path.dirname(os.path.abspath(__file__))
gs = json.load(open(os.path.join(H, "games.json")))["games"]
pg = {g["key"]: json.load(open(os.path.join(H, "per_game", g["key"] + ".json"))) for g in gs}
def r(k, e):
    f = pg[k]["firsts"].get(e); return f["round"] if f else None
print("wins with a spike touching our economy by r200 (top3 / any_cut / touch / first spike-covered drop / end):")
for g in gs:
    if g["result"] == "win" and (r(g["key"], "spike_touch") or 999) <= 200:
        sd = [x["round"] for x in pg[g["key"]]["drops"] if x["cause"] == "spike"]
        print("  %s %s v%d %s top3=%s anycut=%s touch=%s spike_drop=%s %s r%s" % (g["key"][:10], g["map"], g["version"], g["opp_name"],
              r(g["key"], "top3_spike"), r(g["key"], "any_cut_spike"), r(g["key"], "spike_touch"), sd[:1],
              pg[g["key"]]["numeric"]["win_condition"], pg[g["key"]]["numeric"]["end_round"]))
print("top-five stratum: other losses with event by r200")
for e in ("top3_spike", "any_cut_spike", "spike_touch", "spike_kill3"):
    ns = [g for g in gs if g["result"] == "loss" and g["ss_round"] is None and g["top5"]]
    n = sum(1 for g in ns if ((pg[g["key"]]["numeric"].get(e) if e.startswith("spike_kill") else r(g["key"], e)) or 999) <= 200)
    print("  %s %d/%d" % (e, n, len(ns)))
print("SS losses where top3_spike never fires, any_cut_spike round:")
print("  ", [(g["key"][:8] + "_" + g["key"].split("_")[1], g["map"], r(g["key"], "any_cut_spike")) for g in gs if g["ss_round"] is not None and r(g["key"], "top3_spike") is None])
k = [g["key"] for g in gs if g["key"].startswith("675ed986") and g["map"] == "dovre"][0]
print("AD dovre", k, "drops:")
for x in pg[k]["drops"][:6]:
    print("  ", json.dumps(x)[:400])
rows = [x for x in pg[k]["rows"] if x["r"] in (45, 50, 100, 150, 200)]
for x in rows: print("  ", {a: x[a] for a in ("r", "harv", "conn", "cuts", "cut_cov_spike", "harv_cov")})
import statistics as S
def q(xs):
    xs = sorted(xs); return (len(xs), xs[0], S.median(xs), xs[-1]) if xs else None
print("event round (n, min, median, max): SS losses vs wins against the top five")
for e in ("top3_spike", "any_cut_spike", "spike_touch"):
    a = [r(g["key"], e) for g in gs if g["ss_round"] is not None and r(g["key"], e) is not None]
    b = [r(g["key"], e) for g in gs if g["result"] == "win" and g["top5"] and r(g["key"], e) is not None]
    print("  %-14s SS %s  top5 wins %s" % (e, q(a), q(b)))
print("unconnected harvesters (harv - conn) at r200, games still running at r200: (n, min, median, max)")
for nm, f in (("SS", lambda g: g["ss_round"] is not None), ("other loss", lambda g: g["result"] == "loss" and g["ss_round"] is None),
              ("win top5", lambda g: g["result"] == "win" and g["top5"]), ("win rest", lambda g: g["result"] == "win" and not g["top5"])):
    v = [x["harv"] - x["conn"] for g in gs if f(g) for x in pg[g["key"]]["rows"] if x["r"] == 200]
    print("  %-10s %s  share>=3: %d" % (nm, q(v), sum(1 for x in v if x >= 3)))
