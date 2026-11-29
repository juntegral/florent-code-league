"""Review (docs/review-arg12c-2026-11-27.md): is C1' harm filter (na3) of docs/selection-argument-12.md 15.3 (da) a filter?
On the v28 C1 pairs (arm react vs C1-off react, the same puppet): (ga) arm r150 connected Ti harvesters < counterfactual
(ledger.json r150), (na3) our chain buildings (harvester, conveyor, splitter) born in [r_name, 150] fewer in the arm (replay
truth). Counts how often (na3) holds when (ga) holds, and when it does not, on the C1 pairs (worker detached) and the C2 pairs
(nothing detached: the noise mirror). Every replay passes graphfeat.refuse_holdout on both ids.
Usage: FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-c1p-review/harm3.py > experiments/2026-11-27-c1p-review/harm3_log.txt"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
MAT = os.path.join(ROOT, "experiments", "2026-11-27-arg12-material")
CNT = os.path.join(ROOT, "experiments", "2026-11-27-c1p-count")
sys.path.insert(0, MAT)
import lib28 as L  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-26-arg11-count"))
import graphfeat as G  # noqa: E402
import spike_count as SC  # noqa: E402
SC.RMAX = 1000
led = {(x["gid"], x["part"]): x for x in json.load(open(os.path.join(CNT, "ledger.json")))}
CH = ("harvester", "conveyor", "splitter")
print("$ FLORENT_SCRATCH=$F python3 -I experiments/2026-11-27-c1p-review/harm3.py")
games = L.games()
for part in ("C1", "C2"):
    t = {"ga": 0, "ga_na3": 0, "notga": 0, "notga_na3": 0, "n": 0}
    for gid, run in sorted(L.runs().items()):
        g = games[gid]
        k = (gid, part)
        if g["holdout"] or k not in led or "r150" not in led[k]:
            continue
        x = led[k]
        pr = run["pairs"][part]
        G.refuse_holdout(g["path"], g["map"], g["team_id"])
        G.refuse_holdout(g["path"], g["map"], L.common.OUR_ID)
        w = L.wdir(gid)
        ga_, gc_ = SC.Game(os.path.join(w, pr["arm_react"] + ".replay26")), SC.Game(os.path.join(w, pr["cf_react"] + ".replay26"))
        S = g["seat"]
        lo = x["r0"]
        na = sum(1 for l in ga_.life if l["team"] == S and l["kind"] in CH and lo <= l["born"] <= 150)
        nc = sum(1 for l in gc_.life if l["team"] == S and l["kind"] in CH and lo <= l["born"] <= 150)
        ga = x["r150"][0] < x["r150"][2]
        na3 = na < nc
        t["n"] += 1
        t["ga" if ga else "notga"] += 1
        t[("ga" if ga else "notga") + "_na3"] += na3
    print(part, "pairs with r150:", t["n"], "| (ga):", t["ga"], "of which (na3):", t["ga_na3"], "| not (ga):", t["notga"], "of which (na3):", t["notga_na3"])
