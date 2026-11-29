"""Summary of ledger.json against select.json and the v28 cost rows (cf28.json): the C1' cost rule in the ledger form
(docs/selection-argument-12.md 15.3) on the v28 raids, as material (the v28 verdict stands).
  L = 2.5 x (us + op) over [r_name, close] + killed K building value (gain_bld) - (spike Ti + scale term)
python3 -I experiments/2026-11-27-c1p-count/ledger_sum.py > experiments/2026-11-27-c1p-count/ledger_sum_log.txt"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
MAT = os.path.join(HERE, "..", "2026-11-27-arg12-material")
led = {(x["gid"], x["part"]): x for x in json.load(open(os.path.join(HERE, "ledger.json")))}
sel = {x["gid"]: x for x in json.load(open(os.path.join(HERE, "select.json")))}
cf = {(r["gid"], r["part"]): r for r in json.load(open(os.path.join(MAT, "cf28.json")))}
PIN = ("EMPEROR Tung", "Pantheon", "Torsko", "Cookie SE", "Erebus")


def med(x):
    x = sorted(x)
    n = len(x)
    return None if not n else (x[n // 2] if n % 2 else (x[n // 2 - 1] + x[n // 2]) / 2.0)


def hit(r):
    return bool(r.get("scene") and r["fid"]["f1"] and r["fid"]["f2_ok"] and r["scene"]["i"] and r["scene"]["ii"])


print("$ python3 -I experiments/2026-11-27-c1p-count/ledger_sum.py")
for part in ("C1", "C2"):
    print("\n## %s" % part)
    print("| set | raids | us median (harvester-rounds) | op median | L median | L < 0 (cost miss, ledger) | old rule cost miss (literal) | old rule, no delay |")
    print("|---|---|---|---|---|---|---|---|")
    for name, f in (("counted hits", lambda r: hit(r)), ("all raids with a spike <= r150", lambda r: True)):
        rows = []
        for k, r in cf.items():
            if k[1] != part or not r.get("cost") or k not in led or not f(r):
                continue
            x = led[k]
            c = r["cost"]
            L = 2.5 * (x["raid"][0] + x["raid"][1]) + c["gain_bld"] - c["spent_no_delay"]
            rows.append((x["raid"][0], x["raid"][1], L, c["cost_miss"], c["cost_miss_no_delay"]))
        print("| %s | %d | %s | %s | %s | %d | %d | %d |" % (name, len(rows), med([a for a, b, c, d, e in rows]), med([b for a, b, c, d, e in rows]),
              med([c for a, b, c, d, e in rows]), sum(1 for a, b, c, d, e in rows if c < 0), sum(1 for a, b, c, d, e in rows if d), sum(1 for a, b, c, d, e in rows if e)))
print("\n## C1: our side (us, harvester-rounds over [r_name, close]) by G (the v28 raider's counterfactual gives in the window)")
by = {}
for gid, s in sel.items():
    if not s.get("R0") or (gid, "C1") not in led:
        continue
    by.setdefault(min(s["R0"]["G"], 6), []).append(led[(gid, "C1")]["raid"][0])
for g in sorted(by):
    print("G=%s%s raids %d: us median %s, values %s" % (g, "+" if g == 6 else "", len(by[g]), med(by[g]), sorted(by[g])))
print("\n## noise floor: the opponent side before the part's first spike ([r_name, b1 - 1]), per game")
for part in ("C1",):
    v = [x["pre"][1] for k, x in led.items() if k[1] == part and x["pre"][2] > 0]
    print(part, "games", len(v), "median", med(v), "sum", sum(v), "|op pre| <= 10:", sum(1 for a in v if abs(a) <= 10), "values", sorted(v))
print("\n## mirror: C2 pairs (no worker detached): our side over the window")
v = [x["raid"][0] for k, x in led.items() if k[1] == "C2"]
print("C2 pairs", len(v), "us median", med(v), "sum", sum(v), "values", sorted(v))
print("\n## r150 lever inside the game (arm vs part off; the same react puppet), mean per game")
for part in ("C1", "C2"):
    for grp in ("pinned", "others"):
        s = [x for k, x in led.items() if k[1] == part and "r150" in x and ((x["team"] in PIN) == (grp == "pinned"))]
        n = len(s)
        if n:
            print(part, grp, "games", n, "opp arm %.2f cf %.2f | ours arm %.2f cf %.2f" % (
                sum(x["r150"][1] for x in s) / n, sum(x["r150"][3] for x in s) / n, sum(x["r150"][0] for x in s) / n, sum(x["r150"][2] for x in s) / n))
