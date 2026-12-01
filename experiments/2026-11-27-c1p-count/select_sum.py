"""Summary of select.json (select.py). python3 -I experiments/2026-11-27-c1p-count/select_sum.py > experiments/2026-11-27-c1p-count/select_sum_log.txt"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
rows = json.load(open(os.path.join(HERE, "select.json")))


def med(xs):
    xs = sorted(xs)
    n = len(xs)
    return None if not n else (xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2.0)


def q(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(p * len(xs)))] if xs else None


print("$ python3 -I experiments/2026-11-27-c1p-count/select_sum.py")
reach = [r["reach"] for r in rows if r.get("reach") is not None]
print("games", len(rows), "| v28 reach (name -> first raid spike, games with a spike): n=%d median %s q25 %s q75 %s" % (len(reach), med(reach), q(reach, .25), q(reach, .75)))


def p_spike(rn, lim):
    return sum(1 for d in reach if rn + d <= lim) / float(len(reach))


print()
print("| rule | grp | named | name r median | q25 | q75 | named <= r60 | named <= r100 | E[first spike <= r150] (v28 reach) | G = 0 (delay 0 exactly) | G median | D2 median | Dup median |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for rule in ("R0", "RA", "RB", "RC", "RD"):
    for grp in ("pinned", "others", "all"):
        sel = [r for r in rows if grp == "all" or r["grp"] == grp]
        nm = [r[rule] for r in sel if r.get(rule)]
        rr = [x["r"] for x in nm]
        ps = sum(p_spike(x["r"], 150) for x in nm)
        print("| %s | %s | %d/%d | %s | %s | %s | %d | %d | %.1f | %d | %s | %s | %s |" % (
            rule, grp, len(nm), len(sel), med(rr), q(rr, .25), q(rr, .75), sum(1 for x in rr if x <= 60), sum(1 for x in rr if x <= 100), ps,
            sum(1 for x in nm if x["G"] == 0), med([x["G"] for x in nm]), med([x["D2"] for x in nm]), med([x["Dup"] for x in nm])))
print()
print("G = 0 and named <= r100 (a zero-delay raider early enough for the r150 lever), per rule:")
for rule in ("R0", "RA", "RB", "RC", "RD"):
    nm = [r[rule] for r in rows if r.get(rule)]
    z = [x for x in nm if x["G"] == 0 and x["r"] <= 100]
    print(" ", rule, len(z), "of", len(rows), "games; their name rounds", sorted(x["r"] for x in z))
print()
print("Oracle (any worker of RA's kind with G = 0 at a round <= r100): the earliest such round per game")
print()
print("R0 calibration (the v28 raider; raids with a measured delay): model D2 vs measured delay (12.2 (d) 'any' and literal)")
cal = [r for r in rows if r.get("R0") and r["R0"].get("meas_any") is not None]
print("raids", len(cal), "| D2 median %s | measured any median %s | literal median %s | G median %s" % (
    med([r["R0"]["D2"] for r in cal]), med([r["R0"]["meas_any"] for r in cal]), med([r["R0"]["meas_lit"] for r in cal]), med([r["R0"]["G"] for r in cal])))
print("D2 < measured any: %d / %d; D2 = 0 while measured any > 0: %d" % (sum(1 for r in cal if r["R0"]["D2"] < r["R0"]["meas_any"]), len(cal),
      sum(1 for r in cal if r["R0"]["D2"] == 0 and r["R0"]["meas_any"] > 0)))
for k in range(0, 12):
    s = [r for r in cal if r["R0"]["G"] == k]
    if s:
        print("  G=%d raids %d: measured any %s, literal %s" % (k, len(s), sorted(r["R0"]["meas_any"] for r in s), sorted(r["R0"]["meas_lit"] for r in s)))
print("name round of the v28 raider vs measured any: name <= 5:", sorted(r["R0"]["meas_any"] for r in cal if r["R0"]["r"] <= 5),
      "| name > 5:", sorted(r["R0"]["meas_any"] for r in cal if r["R0"]["r"] > 5))
print("v28 raider number at the name: ", sorted((r["R0"]["m"]) for r in rows if r.get("R0")))
print()
ch = [r for r in cal if r["R0"]["counted_hit"]]
print("counted-hit raids", len(ch), "| gain median %s | spent without delay median %s | 2.5 x measured any median %s | 2.5 x literal median %s" % (
    med([r["R0"]["gain"] for r in ch]), med([r["R0"]["spent_no_delay"] for r in ch]), med([2.5 * r["R0"]["meas_any"] for r in ch]), med([2.5 * r["R0"]["meas_lit"] for r in ch])))
sp = [r["spawn"] for r in rows if r.get("spawn")]
print()
print("dedicated spawn at the v28 name round (cf replay truth; the raider alive to close): value median %s, scale term median %s (q25 %s q75 %s), total median %s" % (
    med([s["value"] for s in sp]), med([s["scale_term"] for s in sp]), q([s["scale_term"] for s in sp], .25), q([s["scale_term"] for s in sp], .75),
    med([s["value"] + s["scale_term"] for s in sp])))
spc = [r for r in ch if r.get("spawn")]
print("counted-hit raids with the spawn cost in place of the delay: cost miss %d / %d (gain < spent without delay + spawn value + spawn scale term)" % (
    sum(1 for r in spc if r["R0"]["gain"] < r["R0"]["spent_no_delay"] + r["spawn"]["value"] + r["spawn"]["scale_term"]), len(spc)))
print("  same with the raider's life cut at name + 60 (scale term x 60 / (close - name)): %d / %d" % (
    sum(1 for r in spc if r["R0"]["gain"] < r["R0"]["spent_no_delay"] + r["spawn"]["value"] + r["spawn"]["scale_term"] * min(1.0, 60.0 / max(1, 190 - r["R0"]["r"]))), len(spc)))
