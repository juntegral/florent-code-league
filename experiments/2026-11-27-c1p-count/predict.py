"""C1' predictions before results (docs/selection-argument-12.md 15.1, 15.6): the ledger cost rule (15.3) on the v28 counted-hit
raids with the raider's side replaced, per selection option (model, the v28 raids as the only material):
  R0     as measured (us, op from ledger.json)
  RC     us -> the median us of the v28 raids whose counterfactual G equals RC's G in that game (G-conditional, select.json),
         op scaled by (close - b1') / (close - b1) where b1' = RC's name round + the game's v28 reach (name -> first spike)
  spawn  us -> 0, minus the spawn value and the builder's scale term (select.json spawn, raider alive to close)
L = 2.5 x (us + op) + gain_bld - spent_no_delay; cost miss = L < 0.
python3 -I experiments/2026-11-27-c1p-count/predict.py > experiments/2026-11-27-c1p-count/predict_log.txt"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
MAT = os.path.join(HERE, "..", "2026-11-27-arg12-material")
led = {x["gid"]: x for x in json.load(open(os.path.join(HERE, "ledger.json"))) if x["part"] == "C1"}
sel = {x["gid"]: x for x in json.load(open(os.path.join(HERE, "select.json")))}
cf = {r["gid"]: r for r in json.load(open(os.path.join(MAT, "cf28.json"))) if r["part"] == "C1"}


def med(x):
    x = sorted(x)
    n = len(x)
    return None if not n else (x[n // 2] if n % 2 else (x[n // 2 - 1] + x[n // 2]) / 2.0)


byG = {}
for gid, s in sel.items():
    if s.get("R0") and gid in led:
        byG.setdefault(min(s["R0"]["G"], 6), []).append(led[gid]["raid"][0])
usG = {g: med(v) for g, v in byG.items()}
print("$ python3 -I experiments/2026-11-27-c1p-count/predict.py")
print("G-conditional us medians (v28 raids):", usG)
rows = []
for gid, r in cf.items():
    if not (r.get("scene") and r["fid"]["f1"] and r["fid"]["f2_ok"] and r["scene"]["i"] and r["scene"]["ii"]) or not r.get("cost") or gid not in led:
        continue
    x, s, c = led[gid], sel[gid], r["cost"]
    base = c["gain_bld"] - c["spent_no_delay"]
    L0 = 2.5 * (x["raid"][0] + x["raid"][1]) + base
    out = {"gid": gid, "team": r["team"], "L0": L0}
    rc = s.get("RC")
    if rc and s.get("reach") is not None:
        b1n = rc["r"] + s["reach"]
        close = x["close"]
        if b1n <= 150:
            f = max(0.0, (close - b1n)) / max(1.0, close - x["b1"])
            out["LRC"] = 2.5 * (usG[min(rc["G"], 6)] + x["raid"][1] * f) + base
        else:
            out["LRC"] = None      # no spike <= r150: not a raid of the cost unit
    sp = s.get("spawn")
    if sp:
        out["Lsp"] = 2.5 * x["raid"][1] + base - sp["value"] - sp["scale_term"]
    rows.append(out)
print("counted-hit raids", len(rows))
for k in ("L0", "LRC", "Lsp"):
    v = [o[k] for o in rows if o.get(k) is not None]
    print("%s: raids with a value %d, cost miss %d (share %.2f), L median %s, L sum %.0f; no spike <= r150 under the rule: %d" % (
        k, len(v), sum(1 for a in v if a < 0), sum(1 for a in v if a < 0) / max(1, len(v)), med(v), sum(v), sum(1 for o in rows if k in o and o[k] is None)))


def ring_first():
    """ring-first order (15.2), model: each cut spike of the raid that had a ring spot in sight (ringcut.json) gains the mean
    ring - cut difference (107.1 - 46.2 = 60.9, the v28 means); RC scales the extra like op (f); spawn as R0."""
    rc = json.load(open(os.path.join(HERE, "ringcut.json")))
    ext = {}
    for x in rc:
        if x["kind"] == "cut" and x["ring_opt"] > 0:
            ext[(x["team"], x["map"])] = ext.get((x["team"], x["map"]), 0) + 60.9
    print("\nring-first (model): extra gain per raid = 60.9 x cut spikes with a ring spot in sight")
    out = {"L0": [], "LRC": [], "Lsp": []}
    for gid, r in cf.items():
        if not (r.get("scene") and r["fid"]["f1"] and r["fid"]["f2_ok"] and r["scene"]["i"] and r["scene"]["ii"]) or not r.get("cost") or gid not in led:
            continue
        x, s, c = led[gid], sel[gid], r["cost"]
        e = ext.get((r["team"], r["map"]), 0.0)
        base = c["gain_bld"] - c["spent_no_delay"]
        out["L0"].append(2.5 * (x["raid"][0] + x["raid"][1]) + base + e)
        rc_ = s.get("RC")
        if rc_ and s.get("reach") is not None and rc_["r"] + s["reach"] <= 150:
            f = max(0.0, x["close"] - rc_["r"] - s["reach"]) / max(1.0, x["close"] - x["b1"])
            out["LRC"].append(2.5 * (usG[min(rc_["G"], 6)] + x["raid"][1] * f) + base + e * f)
        if s.get("spawn"):
            out["Lsp"].append(2.5 * x["raid"][1] + base - s["spawn"]["value"] - s["spawn"]["scale_term"] + e)
    for k, v in out.items():
        print("%s + ring-first: raids %d, cost miss %d (share %.2f), L median %s, L sum %.0f" % (k, len(v), sum(1 for a in v if a < 0), sum(1 for a in v if a < 0) / max(1, len(v)), med(v), sum(v)))


ring_first()
