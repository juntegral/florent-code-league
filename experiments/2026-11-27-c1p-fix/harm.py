"""C1' review fix 4 (docs/selection-argument-12.md 16.4, before any result): the harm filter tied to the raider's titanium.
Design check on v28 (not evidence). Reads cut.json (this folder). No replay is decoded.
  (ga)  arm r150 connected Ti harvesters of ours < counterfactual's (cut.json series[150]).
  (na3') some chain building of ours (harvester, conveyor, splitter) born at t in [r_name, 150] in the counterfactual and not
        standing on that tile in the arm by t, with: arm titanium at t - 1 < its arm cost at t - 1 <= that titanium + the
        raider's charge by t (builder value + builder tax to min(t, gone), cut.json s_value + s_tax_t): the raider's own
        titanium would have paid for that building then.
  On v28 there is no S arm: the charge is the S model's, put on the v28 arm (C1: the roaming raider; C2: nothing detached).
  So the C2 rows and the C1 rows without (ga) say how often the filter passes when the raider's charge did not happen (noise).
Usage: python3 -I experiments/2026-11-27-c1p-fix/harm.py > experiments/2026-11-27-c1p-fix/harm_log.txt"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
ALL = json.load(open(os.path.join(HERE, "cut.json")))
print("$ python3 -I experiments/2026-11-27-c1p-fix/harm.py")


def na3(x, charge=True):
    for h in x["harm"]:
        if h["ti_arm"] is None:
            continue
        add = ((x["s_value"] or 0) + h["s_tax_t"]) if charge else 0
        if h["ti_arm"] < h["cost_arm"] <= h["ti_arm"] + add:
            return True
    return False


def old_na3(x):
    return bool(x["harm"])


for part in ("C1", "C2"):
    t = dict(n=0, ga=0, ga_new=0, ga_old=0, notga=0, notga_new=0, notga_old=0)
    for x in ALL:
        if x["part"] != part or x["r150"] is None:
            continue
        a = x["r150"]
        ga = a[0] < a[2]
        t["n"] += 1
        k = "ga" if ga else "notga"
        t[k] += 1
        t[k + "_new"] += na3(x)
        t[k + "_old"] += old_na3(x)
    print("%s pairs with r150: %d | (ga) %d: (na3') %d, old-style any missing chain building %d | not (ga) %d: (na3') %d, old-style %d" % (
        part, t["n"], t["ga"], t["ga_new"], t["ga_old"], t["notga"], t["notga_new"], t["notga_old"]))
print("harm pairs ((ga) and (na3')) by opponent, C1:")
by = {}
for x in ALL:
    if x["part"] == "C1" and x["r150"] is not None and x["r150"][0] < x["r150"][2] and na3(x):
        by[x["team"]] = by.get(x["team"], 0) + 1
print("  ", dict(sorted(by.items())))
