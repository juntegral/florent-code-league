#!/usr/bin/env python3
"""Recall / precision / lead time of each early signal against a TRUTH label built from what actually damaged us
(damage.jsonl), not from the opponent's name. Thresholds below were written before this table was printed.
Truth labels (a game can carry several):
  T_SPIKE  >= 2 of our buildings destroyed by enemy spikes by r100
  T_BASH   >= 2 of our buildings destroyed by enemy builder attacks by r100
  T_WALL   >= 3 enemy barriers placed at Chebyshev <= 2 of our core by r100 (placed, seen or not)
  T_SIEGE  >= 54 core damage (3 hits) from enemy sentinels by r200
Signals: as analyze2 (seen by our units), BASH = first enemy builder attack on our building (truth proxy).
Usage: python3 -I analyze3.py   (prints analyze2's tables first; this script's output starts at "[T8]")"""
import os, sys
import statistics as S
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze2 as A
ob, dm, SG, war = A.ob, A.dm, A.SG, A.war

def truth(k):
    d = dm[k]
    t = set()
    if d["lost"].get("spike", {}).get("100", 0) >= 2:
        t.add("T_SPIKE")
    if d["lost"].get("builder", {}).get("100", 0) >= 2:
        t.add("T_BASH")
    if sum(1 for x in ob[k]["ent"]["barrier"] if x[2] <= 2 and x[0] <= 100) >= 3:
        t.add("T_WALL")
    if d["dmg"].get("sentinel", {}).get("core", {}).get("200", 0) >= 54:
        t.add("T_SIEGE")
    return t

TR = {k: truth(k) for k in war}
print("\n[T8] truth labels per opponent (games of 30; a game can carry several; NONE = no label)")
opps = A.opps
labs = ("T_WALL", "T_SPIKE", "T_BASH", "T_SIEGE")
for o in opps:
    g = [k for k in war if ob[k]["opponent"] == o]
    print("  %-22s " % o + "  ".join("%s %2d" % (l, sum(l in TR[k] for k in g)) for l in labs) + "  none %2d | won %2d GO %2d" % (
        sum(not TR[k] for k in g), sum(ob[k]["won"] for k in g), sum(ob[k]["go"] is not None for k in g)))
print("  outcome by number of labels:")
for n in (0, 1, 2, 3, 4):
    g = [k for k in war if len(TR[k]) == n]
    if g:
        print("    labels %d: games %3d won %3d GO %3d PLACE %3d never-voltium-60 %3d" % (n, len(g), sum(ob[k]["won"] for k in g),
              sum(ob[k]["go"] is not None for k in g), sum(ob[k]["place"] is not None for k in g), sum(dm[k]["volt"]["v60"] is None for k in g)))
for l in labs:
    g = [k for k in war if l in TR[k]]
    print("    %-8s: games %3d won %3d GO %3d PLACE %3d never-voltium-60 %3d" % (l, len(g), sum(ob[k]["won"] for k in g),
          sum(ob[k]["go"] is not None for k in g), sum(ob[k]["place"] is not None for k in g), sum(dm[k]["volt"]["v60"] is None for k in g)))

PAIR = (("T_WALL", "WALL1"), ("T_WALL", "WALL2"), ("T_SPIKE", "SPIKE"), ("T_BASH", "BASH"), ("T_BASH", "COREVIS"), ("T_SIEGE", "SIEGE"),
        ("T_SIEGE", "HIT"), ("T_SIEGE", "SENT7"))
print("\n[T9] recall (signal true by R among games with the label) and precision (label among games with the signal by R)")
print("  %-8s %-8s %5s | " % ("label", "signal", "n") + " | ".join("R<=%-3d rec  prec " % R for R in (25, 40, 60, 100)))
for l, s in PAIR:
    pos = [k for k in war if l in TR[k]]
    line = "  %-8s %-8s %5d | " % (l, s, len(pos))
    for R in (25, 40, 60, 100):
        fired = [k for k in war if SG[k][s] is not None and SG[k][s] <= R]
        tp = sum(1 for k in fired if l in TR[k])
        line += "   %3d/%-3d %3d/%-3d | " % (tp, len(pos), tp, len(fired))
    print(line)

def q(x):
    x = sorted(x)
    return "%4d/%5g/%4d n%3d" % (x[0], S.median(x), x[-1], len(x)) if x else "-"
def qq(x):
    x = sorted(x)
    n = len(x)
    return "p10 %g p25 %g med %g p75 %g" % (x[n // 10], x[n // 4], S.median(x), x[(3 * n) // 4]) if x else "-"
print("\n[T10] lead time in rounds = (first damage of that cause) - (signal first true); positive = warned before damage")
def fd(k, keys):
    v = [dm[k]["firstd"].get(c) for c in keys]
    v = [x for x in v if x is not None]
    return min(v) if v else None
rows = (("T_SPIKE", "SPIKE", ("spike|bld", "spike|bot")), ("T_SIEGE", "SIEGE", ("sentinel|core",)), ("T_SIEGE", "SENT7", ("sentinel|core",)),
        ("T_SIEGE", "NEAR", ("sentinel|core",)), ("T_BASH", "COREVIS", ("builder|bld",)), ("T_BASH", "NEAR", ("builder|bld",)))
for l, s, keys in rows:
    v = [fd(k, keys) - SG[k][s] for k in war if l in TR[k] and SG[k][s] is not None and fd(k, keys) is not None]
    print("  %-8s %-8s %s | %s | warned (lead > 0): %d" % (l, s, q(v), qq(v), sum(1 for x in v if x > 0)))
anyseen = {k: min([b[1] for b in ob[k]["bots"] if b[1] is not None], default=None) for k in war}
v = [fd(k, ("builder|bld",)) - anyseen[k] for k in war if "T_BASH" in TR[k] and anyseen[k] is not None and fd(k, ("builder|bld",)) is not None]
print("  %-8s %-8s %s | %s | warned: %d" % ("T_BASH", "ANYBOT", q(v), qq(v), sum(1 for x in v if x > 0)))
v = [SG[k]["WALL3"] - SG[k]["WALL1"] for k in war if "T_WALL" in TR[k] and SG[k]["WALL3"] is not None and SG[k]["WALL1"] is not None]
print("  %-8s %-8s %s | %s   (first barrier seen -> third barrier seen)" % ("T_WALL", "WALL1", q(v), qq(v)))
v = [SG[k]["WALL1"] - SG[k]["COREVIS"] for k in war if "T_WALL" in TR[k] and SG[k]["WALL1"] is not None and SG[k]["COREVIS"] is not None]
print("  %-8s %-8s %s | %s   (enemy builder in core vision -> first barrier seen)" % ("T_WALL", "COREVIS", q(v), qq(v)))
print("\n[T11] the signal comes before our voltium_collected reaches 60 (or it never does): games with the label")
for l, s in (("T_WALL", "WALL2"), ("T_SPIKE", "SPIKE"), ("T_BASH", "BASH"), ("T_SIEGE", "HIT")):
    pos = [k for k in war if l in TR[k] and SG[k][s] is not None]
    b = sum(1 for k in pos if dm[k]["volt"]["v60"] is None or SG[k][s] < dm[k]["volt"]["v60"])
    nv = sum(1 for k in pos if dm[k]["volt"]["v60"] is None)
    print("  %-8s %-6s before v60 or never: %3d of %3d (never reached 60: %d)" % (l, s, b, len(pos), nv))
print("\n[T12] protected matchups (5m, Leviathan): first round ANY of WALL2 / SPIKE / (SIEGE and HIT) / BASH is true, against our GO round")
for o in ("5m", "Leviathan"):
    g = [k for k in war if ob[k]["opponent"] == o]
    def first_any(k):
        s = SG[k]
        c = [s["WALL2"], s["SPIKE"], s["BASH"]]
        if s["SIEGE"] is not None and s["HIT"] is not None:
            c.append(max(s["SIEGE"], s["HIT"]))
        c = [x for x in c if x is not None]
        return min(c) if c else None
    fa = {k: first_any(k) for k in g}
    before = [k for k in g if fa[k] is not None and (ob[k]["go"] is None or fa[k] < ob[k]["go"])]
    print("  %-10s any signal ever (<=400): %2d/30 | by r60: %2d | by r100: %2d | before our GO (or no GO): %2d (of those won %d)" % (
        o, sum(fa[k] is not None for k in g), sum(1 for k in g if fa[k] is not None and fa[k] <= 60), sum(1 for k in g if fa[k] is not None and fa[k] <= 100),
        len(before), sum(ob[k]["won"] for k in before)))
