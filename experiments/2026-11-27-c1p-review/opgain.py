"""Review (docs/review-arg12c-2026-11-27.md): on the v28 C1 counted-hit raids, the opponent side of the C1' ledger
(2.5 x op over [r_name, close], experiments/2026-11-27-c1p-count/ledger.json) against the old rule's cut-flow gain
(cf28.json cost: gain - gain_bld = 2.5 x cut rounds of the killed K), and the cost-miss count of the dedicated spawn S under
(a) the old gain with no delay term, (b) the ledger with us = 0 (predict.py Lsp), (c) the ledger with the v28 measured us.
Also the scale term recomputed per build: extra = floor(base x (s + 20) / 100) - floor(base x s / 100) per build in
(r_name, close] of the counterfactual replay (s = our scale before that build), against select.py's 20 / s0 x spend.
Read-only on the count folder; no replay is decoded except through select.json/ledger.json/cf28.json, plus (scale part)
the counterfactual replays already decoded by select.py, after graphfeat.refuse_holdout on both ids.
Usage: FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-c1p-review/opgain.py > experiments/2026-11-27-c1p-review/opgain_log.txt"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
CNT = os.path.join(ROOT, "experiments", "2026-11-27-c1p-count")
MAT = os.path.join(ROOT, "experiments", "2026-11-27-arg12-material")
sys.path.insert(0, MAT)
import lib28 as L  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-26-arg11-count"))
import graphfeat as G  # noqa: E402
import spike_count as SC  # noqa: E402
SC.RMAX = 1000
import importlib.util  # noqa: E402
_sp = importlib.util.spec_from_file_location("c1p_select", os.path.join(CNT, "select.py"))
SEL = importlib.util.module_from_spec(_sp)
_sp.loader.exec_module(SEL)  # the count's own BASE / SHARE / scale (main() not run)

led = {x["gid"]: x for x in json.load(open(os.path.join(CNT, "ledger.json"))) if x["part"] == "C1"}
sel = {x["gid"]: x for x in json.load(open(os.path.join(CNT, "select.json")))}
cf = {r["gid"]: r for r in json.load(open(os.path.join(MAT, "cf28.json"))) if r["part"] == "C1"}


def med(x):
    x = sorted(x)
    n = len(x)
    return None if not n else (x[n // 2] if n % 2 else (x[n // 2 - 1] + x[n // 2]) / 2.0)


def hit(r):
    return bool(r.get("scene") and r["fid"]["f1"] and r["fid"]["f2_ok"] and r["scene"]["i"] and r["scene"]["ii"])


print("$ FLORENT_SCRATCH=$F python3 -I experiments/2026-11-27-c1p-review/opgain.py")
rows = []
games = L.games()
runs = L.runs()
for gid, r in sorted(cf.items()):
    if not hit(r) or not r.get("cost") or gid not in led or not sel[gid].get("spawn"):
        continue
    x, s, c = led[gid], sel[gid], r["cost"]
    old_flow = c["gain"] - c["gain_bld"]
    op25 = 2.5 * x["raid"][1]
    sp = s["spawn"]
    # per-build scale extra on the counterfactual replay (our seat), (r_name, close]
    g = games[gid]
    G.refuse_holdout(g["path"], g["map"], g["team_id"])
    G.refuse_holdout(g["path"], g["map"], L.common.OUR_ID)
    pr = runs[gid]["pairs"]["C1"]
    gc = SC.Game(os.path.join(L.wdir(gid), pr["cf_react"] + ".replay26"))
    S = g["seat"]
    r0 = s["R0"]["r"]
    close = min(190, gc.R)
    exact = 0
    for l in gc.life:
        if l["team"] == S and l["kind"] in SEL.BASE and r0 < l["born"] <= close:
            sc = SEL.scale(gc, S, l["born"] - 1)
            b = SEL.BASE[l["kind"]]
            exact += b * (sc + 20) // 100 - b * sc // 100
    rows.append(dict(gid=gid, team=r["team"], map=r["map"], old_flow=old_flow, op25=op25, gain_bld=c["gain_bld"],
                     snd=c["spent_no_delay"], val=sp["value"], st=sp["scale_term"], st_exact=exact, us=x["raid"][0],
                     after=2.5 * (x["raid"][1] - x["pre"][1]), b1=x["b1"], close=x["close"]))
print("counted-hit raids", len(rows))
print("old cut-flow gain (2.5 x cut rounds) median %s sum %.0f | ledger opponent side 2.5 x op median %s sum %.0f | op > old flow in %d / %d" % (
    med([o["old_flow"] for o in rows]), sum(o["old_flow"] for o in rows), med([o["op25"] for o in rows]), sum(o["op25"] for o in rows),
    sum(1 for o in rows if o["op25"] > o["old_flow"]), len(rows)))
print("scale term: select.py 20/s0 x spend median %s sum %.0f | per-build exact median %s sum %.0f | ratio of sums %.2f" % (
    med([o["st"] for o in rows]), sum(o["st"] for o in rows), med([o["st_exact"] for o in rows]), sum(o["st_exact"] for o in rows),
    sum(o["st_exact"] for o in rows) / max(1.0, sum(o["st"] for o in rows))))
for name, f in (
        ("(a) old gain, spawn in place of delay, select.py scale term", lambda o: o["gain_bld"] + o["old_flow"] - o["snd"] - o["val"] - o["st"]),
        ("(a') old gain, exact scale term", lambda o: o["gain_bld"] + o["old_flow"] - o["snd"] - o["val"] - o["st_exact"]),
        ("(b) ledger, us = 0 (predict Lsp), select.py scale term", lambda o: o["op25"] + o["gain_bld"] - o["snd"] - o["val"] - o["st"]),
        ("(b') ledger, us = 0, exact scale term", lambda o: o["op25"] + o["gain_bld"] - o["snd"] - o["val"] - o["st_exact"]),
        ("(c) ledger, us = v28 measured (P4 failing side), select.py scale term", lambda o: 2.5 * o["us"] + o["op25"] + o["gain_bld"] - o["snd"] - o["val"] - o["st"]),
        ("(d) ledger, us = -40 (P4 lower edge), exact scale term", lambda o: 2.5 * -40 + o["op25"] + o["gain_bld"] - o["snd"] - o["val"] - o["st_exact"])):
    v = [f(o) for o in rows]
    print("%s: cost miss %d / %d, L median %s" % (name, sum(1 for a in v if a < 0), len(v), med(v)))
print()
print("per raid: team map b1 close | old_flow op25 after-first-spike | us | spawn value, scale term, exact")
for o in rows:
    print(" ", o["team"][:10], o["map"], o["b1"], o["close"], "|", o["old_flow"], o["op25"], o["after"], "|", o["us"], "|", o["val"], o["st"], o["st_exact"])
