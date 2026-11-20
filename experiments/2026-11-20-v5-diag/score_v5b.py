#!/usr/bin/env python3
"""Score v5b_predictions.md P1-P5 from the v5b_gates.sh records (and experiments/2026-11-20-v5-local/b_v5.jsonl for P3).
Only failed commands get an `EXIT n` line. m per unit as the referee (loop/referee.py docstring): per seat the share of
titanium collected (a destroyed core counts 1 / 0) minus 0.5, averaged over the two seats."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))


def rows(p):
    return [json.loads(l) for l in open(p)]


def res(d):
    return {k: v for k, v in d["res"].items() if k != "replay"}


def check_exit(rs):
    for d in rs:
        if d["exit"] != 0 or d["res"] is None:
            print("EXIT %s %s" % (d["exit"], d["cmd"]))


V5B = "bots/v5b/c_report.py"
p1, p1m = rows(os.path.join(HERE, "p1_v5b.jsonl")), rows(os.path.join(HERE, "p1_v3.jsonl"))
p2, p2r = rows(os.path.join(HERE, "p2_v5b.jsonl")), rows(os.path.join(HERE, "p2_v4b.jsonl"))
p3 = rows(os.path.join(HERE, "p3_v5b.jsonl"))
p3r = rows(os.path.join(ROOT, "experiments", "2026-11-20-v5-local", "b_v5.jsonl"))
p4 = rows(os.path.join(HERE, "p4_v5b.jsonl"))
for rs in (p1, p1m, p2, p2r, p3, p4):
    check_exit(rs)
mir = {(d["map"], d["seed"]): res(d) for d in p1m}
bad = [(d["a"], d["b"], d["map"], d["seed"]) for d in p1 if res(d) != mir[(d["map"], d["seed"])]]
print("P1 economy maps without a plan, v5b vs v3 = v3 vs v3: %d of %d identical; different: %s -> %s" % (
    len(p1) - len(bad), len(p1), bad, "holds" if not bad else "FALSIFIED"))


def key(d, me, mine):
    return (d["map"], d["b"].replace(mine, me) if d["a"] == mine else d["a"].replace(mine, me), "A" if d["a"] == mine else "B", d["seed"])


ref = {key(d, "X", "bots/v4b/c_report.py"): res(d) for d in p2r}
bad = [key(d, "X", V5B) for d in p2 if res(d) != ref.get(key(d, "X", V5B))]
ores = sorted(set(d["res"][("a" if d["a"] == V5B else "b") + "_titanium_collected"] for d in p2 if d["map"] == "oresund"))
print("P2 oresund/inari, v5b = v4b: %d of %d identical; different: %s; oresund titanium %s -> %s" % (
    len(p2) - len(bad), len(p2), bad, ores, "holds" if not bad else "FALSIFIED"))
ref = {key(d, "X", "bots/v5/c_report.py"): res(d) for d in p3r}
bad = [key(d, "X", V5B) for d in p3 if res(d) != ref.get(key(d, "X", V5B))]
print("P3 combat maps (192 games of v5-local (b)), v5b = v5: %d of %d identical; different: %s -> %s" % (
    len(p3) - len(bad), len(p3), bad, "holds" if not bad else "FALSIFIED (see re-runs)"))
rb = [k for k in bad if "spike_raider" in k[1]]
print("P5 spike_raider games among them: %d of %d identical -> %s" % (
    sum(1 for d in p3 if "spike_raider" in d["a"] + d["b"]) - len(rb), sum(1 for d in p3 if "spike_raider" in d["a"] + d["b"]),
    "holds" if not rb else "FALSIFIED"))


def share(d, t):
    r = d["res"]
    if r["win_condition"] != "titanium_collected":
        return 1.0 if r["winner"] == t else 0.0
    a, b = r["a_titanium_collected"], r["b_titanium_collected"]
    s = (a / (a + b)) if a + b else 0.5
    return s if t == "A" else 1 - s


units = {}
for d in p4:
    t = "A" if d["a"] == V5B else "B"
    units.setdefault((d["map"], d["seed"]), []).append(share(d, t) - 0.5)
ms = {k: sum(v) / len(v) for k, v in units.items()}
nz = {k: round(v, 4) for k, v in ms.items() if abs(v) > 1e-9}
print("P4 loop 005 confirm_new units (v3 opponent): %d units, m != 0 at %s -> %s" % (len(ms), nz, "holds" if not nz else "FALSIFIED"))
per_map = {}
for (mp, sd), v in ms.items():
    per_map.setdefault(mp, []).append(v)
print("   per-map m: %s" % {k[5:]: round(sum(v) / len(v), 4) for k, v in per_map.items()})
