#!/usr/bin/env python3
"""Classifier evaluation from observe.jsonl + damage.jsonl (combat games). Signals use only what our units had in
vision ("seen" rounds of observe.py), except BASH which uses the enemy builder_attack events on our buildings
(observable in the bot as HP loss of a building of ours with an enemy builder orthogonally beside it; that proxy is
NOT measured here: marked "truth").
Signals (first round each is true):
  WALL   k enemy barriers seen at Chebyshev <= 2 of our core footprint (k = 1, 2, 3)
  SPIKE  an enemy spike seen in our half
  SIEGE  an enemy sentinel seen whose line holds a core tile (R-TUR-02);  HIT = first core damage
  BASH   first enemy builder attack on a building of ours (truth)
  NEAR   an enemy builder seen at Chebyshev <= 4 of our core
Usage: python3 -I analyze2.py"""
import json, os, statistics as S
H = os.path.dirname(os.path.abspath(__file__))
ob = {(r["match_id"], r["game"]): r for r in map(json.loads, open(os.path.join(H, "observe.jsonl")))}
dm = {(r["match_id"], r["game"]): r for r in map(json.loads, open(os.path.join(H, "damage.jsonl")))}
war = sorted(k for k, r in ob.items() if r.get("mode") != "eco")
opps = sorted(set(ob[k]["opponent"] for k in war))
RS = (15, 20, 25, 30, 40, 50, 60, 80, 100, 150)

def kth(v, k):
    v = sorted(x for x in v if x is not None)
    return v[k - 1] if len(v) >= k else None

def sig(r):
    e = r["ent"]
    bar = [x[1] for x in e["barrier"] if x[2] <= 2]
    return {"WALL1": kth(bar, 1), "WALL2": kth(bar, 2), "WALL3": kth(bar, 3),
            "SPIKE": kth([x[1] for x in e["spike"] if x[3]], 1), "SPIKE2": kth([x[1] for x in e["spike"] if x[3]], 2),
            "SIEGE": kth([x[1] for x in e["sentinel"] if x[5]], 1), "SENT7": kth([x[1] for x in e["sentinel"] if x[2] <= 7], 1),
            "HIT": r["first"]["core_hit"], "BASH": r["first"]["attack_on_us"], "GUN": kth([x[1] for x in e["gunner"] if x[3]], 1),
            "NEAR": kth([b[3] for b in r["bots"]], 1), "COREVIS": kth([b[2] for b in r["bots"]], 1)}

SG = {k: sig(ob[k]) for k in war}
names = ["WALL1", "WALL2", "WALL3", "SPIKE", "SPIKE2", "SIEGE", "SENT7", "HIT", "BASH", "GUN", "NEAR", "COREVIS"]
print("[T3] games (of 30) in which the signal was true by round R")
for n in names:
    print(" ", n)
    print("    %-22s" % "R <=" + "".join("%5d" % R for R in RS) + "   ever(<=400)")
    for o in opps:
        g = [k for k in war if ob[k]["opponent"] == o]
        print("    %-22s" % o + "".join("%5d" % sum(1 for k in g if SG[k][n] is not None and SG[k][n] <= R) for R in RS)
              + "   %5d" % sum(1 for k in g if SG[k][n] is not None))

print("\n[T4] signal before our voltium reached 60 (the GO stock gate) or with voltium never reaching 60: games of 30")
for n in ("WALL2", "SPIKE", "SIEGE", "HIT", "BASH", "NEAR"):
    s = "  %-7s" % n
    for o in opps:
        g = [k for k in war if ob[k]["opponent"] == o]
        c = sum(1 for k in g if SG[k][n] is not None and (dm[k]["volt"]["v60"] is None or SG[k][n] < dm[k]["volt"]["v60"]))
        s += " | %s %2d" % (o[:9], c)
    print(s)

def classify(k, R):
    """Priority rule evaluated with what was seen by round R (thresholds fixed BEFORE looking at outcome columns)."""
    s = SG[k]
    t = lambda n: s[n] is not None and s[n] <= R
    if t("WALL2"):
        return "WALL"
    if t("SPIKE"):
        return "SPIKE"
    if t("SIEGE") and t("HIT"):
        return "SIEGE"
    if t("BASH"):
        return "BASH"
    return "NONE"

print("\n[T5] class by the priority rule WALL2 > SPIKE > (SIEGE and HIT) > BASH > NONE, evaluated at round R: games per opponent")
for R in (25, 40, 60, 80, 100):
    print("  R = %d" % R)
    for o in opps:
        g = [k for k in war if ob[k]["opponent"] == o]
        c = {}
        for k in g:
            c[classify(k, R)] = c.get(classify(k, R), 0) + 1
        print("    %-22s " % o + "  ".join("%s %2d" % (n, c.get(n, 0)) for n in ("NONE", "WALL", "SPIKE", "SIEGE", "BASH")))

print("\n[T6] outcome by class at R = 60 (all opponents): games, won, GO, PLACE, never voltium 60")
for cl in ("NONE", "WALL", "SPIKE", "SIEGE", "BASH"):
    g = [k for k in war if classify(k, 60) == cl]
    print("  %-6s games %3d won %3d GO %3d PLACE %3d never60 %3d" % (cl, len(g), sum(ob[k]["won"] for k in g), sum(ob[k]["go"] is not None for k in g),
          sum(ob[k]["place"] is not None for k in g), sum(dm[k]["volt"]["v60"] is None for k in g)))
print("  5m + Leviathan only:")
for cl in ("NONE", "WALL", "SPIKE", "SIEGE", "BASH"):
    g = [k for k in war if classify(k, 60) == cl and ob[k]["opponent"] in ("5m", "Leviathan")]
    print("  %-6s games %3d won %3d GO %3d PLACE %3d" % (cl, len(g), sum(ob[k]["won"] for k in g), sum(ob[k]["go"] is not None for k in g), sum(ob[k]["place"] is not None for k in g)))

print("\n[T7] lead times (rounds, min/median/max n): signal -> consequence")
def q(x):
    x = sorted(x)
    return "%4d/%5g/%4d n%2d" % (x[0], S.median(x), x[-1], len(x)) if x else "-"
for o in opps:
    g = [k for k in war if ob[k]["opponent"] == o]
    a = [SG[k]["HIT"] - SG[k]["SIEGE"] for k in g if SG[k]["SIEGE"] is not None and SG[k]["HIT"] is not None]
    b = [SG[k]["SIEGE"] - SG[k]["NEAR"] for k in g if SG[k]["SIEGE"] is not None and SG[k]["NEAR"] is not None]
    c = [ob[k]["turns"] - SG[k]["HIT"] for k in g if SG[k]["HIT"] is not None and not ob[k]["won"] and ob[k]["win_condition"] == "core_destroyed"]
    d = [SG[k]["WALL2"] - SG[k]["COREVIS"] for k in g if SG[k]["WALL2"] is not None and SG[k]["COREVIS"] is not None]
    e = [dm[k]["volt"]["last_rise"] - SG[k]["SPIKE"] for k in g if SG[k]["SPIKE"] is not None and dm[k]["volt"]["last_rise"] is not None and not ob[k]["won"]]
    print("  %-22s siege seen->core hit %s | enemy builder near->siege seen %s | core hit->core destroyed (losses) %s" % (o, q(a), q(b), q(c)))
    print("  %-22s enemy builder in core vision->WALL2 %s | (losses) spike seen->last voltium rise %s" % ("", q(d), q(e)))
