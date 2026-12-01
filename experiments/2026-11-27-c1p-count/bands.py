"""C1' bands and checks before results (docs/selection-argument-12.md 15.4, 15.5, 15.6), from select.json, ledger.json, cf28.json:
  - firing bands of C1' on the pinned five (n = 30 non-oresund games): p from the RC model on the v28 counterfactual logs
    (name <= r150; name <= r100), band = lower(n, p) of experiments/2026-11-27-arg12-count/bands.py (P(X <= k - 1) <= 0.025)
  - the ledger's drift check on the v28 counted-hit raids: |op before the first spike| > |op after it|
  - C2: kinds of the first scenes and the ledger L by kind
python3 -I experiments/2026-11-27-c1p-count/bands.py > experiments/2026-11-27-c1p-count/bands_log.txt"""
import json, os, sys
from math import comb
HERE = os.path.dirname(os.path.abspath(__file__))
MAT = os.path.join(HERE, "..", "2026-11-27-arg12-material")


def lower(n, p, a=0.025):
    cum = 0.0
    for k in range(n + 1):
        cum += comb(n, k) * p ** k * (1 - p) ** (n - k)
        if cum > a:
            return k
    return n


sel = json.load(open(os.path.join(HERE, "select.json")))
led = {(x["gid"], x["part"]): x for x in json.load(open(os.path.join(HERE, "ledger.json")))}
cf = {(r["gid"], r["part"]): r for r in json.load(open(os.path.join(MAT, "cf28.json")))}
print("$ python3 -I experiments/2026-11-27-c1p-count/bands.py")
pin = [s for s in sel if s["grp"] == "pinned"]
reach = [s["reach"] for s in sel if s.get("reach") is not None]
for lim in (150, 100):
    k = sum(1 for s in pin if s.get("RC") and s["RC"]["r"] <= lim)
    p = k / 30.0
    print("RC name <= r%d on the pinned five: %d / %d (p %.3f); band at n = 30: >= %d; at n = 24: >= %d; at n = 28: >= %d" % (lim, k, len(pin), p, lower(30, p), lower(24, p), lower(28, p)))
e = sum(sum(1 for d in reach if s["RC"]["r"] + d <= 150) / float(len(reach)) for s in pin if s.get("RC"))
p = e / 30.0
print("RC first raid spike <= r150 on the pinned five (v28 reach distribution, model): expected %.1f / 30 (p %.3f); band at n = 30: >= %d" % (e, p, lower(30, p)))
print()
ch = [k for k, r in cf.items() if k[1] == "C1" and r.get("scene") and r["fid"]["f1"] and r["fid"]["f2_ok"] and r["scene"]["i"] and r["scene"]["ii"] and r.get("cost") and k in led]
dr = [k for k in ch if abs(led[k]["pre"][1]) > abs(led[k]["raid"][1] - led[k]["pre"][1])]
print("ledger drift check, v28 C1 counted-hit raids: |op pre| > |op after the first spike| in %d / %d (1/3 line %.1f)" % (len(dr), len(ch), len(ch) / 3.0))
allr = [k for k, r in cf.items() if k[1] == "C1" and r.get("cost") and k in led]
dr2 = [k for k in allr if abs(led[k]["pre"][1]) > abs(led[k]["raid"][1] - led[k]["pre"][1])]
print("  all raids with a spike <= r150: %d / %d" % (len(dr2), len(allr)))
print()
print("C2 first scenes by kind (all scenes) and ledger L of the raids with a cost row:")
for kind in ("ring", "cut"):
    sc = [r for k, r in cf.items() if k[1] == "C2" and r.get("scene") and r["scene"].get("kind") == kind]
    Ls = []
    for r in sc:
        k = (r["gid"], "C2")
        if r.get("cost") and k in led:
            Ls.append(2.5 * (led[k]["raid"][0] + led[k]["raid"][1]) + r["cost"]["gain_bld"] - r["cost"]["spent_no_delay"])
    print("  %s: scenes %d, raids with cost %d, L < 0: %d, L values %s" % (kind, len(sc), len(Ls), sum(1 for v in Ls if v < 0), sorted(round(v) for v in Ls)))
PIN = ("EMPEROR Tung", "Pantheon", "Torsko", "Cookie SE", "Erebus")
sc2 = [r for k, r in cf.items() if k[1] == "C2" and r.get("scene") and r["scene"].get("b") is not None]
print("C2 first scenes: %d; b <= 150: %d; ring: %d (pinned five: %d of %d)" % (len(sc2), sum(1 for r in sc2 if r["scene"]["b"] <= 150),
      sum(1 for r in sc2 if r["scene"].get("kind") == "ring"), sum(1 for r in sc2 if r["scene"].get("kind") == "ring" and r["team"] in PIN), sum(1 for r in sc2 if r["team"] in PIN)))
