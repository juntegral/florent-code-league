"""Which r<=80 observable signals tell what the opponent will do, and which answers paid against each type.
Usage: python3 -I experiments/2026-11-29-fluid-strategy/signals.py > experiments/2026-11-29-fluid-strategy/signals.txt
Inputs: fluid_sides.jsonl (this folder) joined with ../2026-11-29-top7-study/sides.jsonl (gid + team: conn_ti at r200,
turret first rounds). oresund out. Targets: HIT = O damages T's core by r400; ECO = O titanium collected by r200 >= 700.
For each signal: P(target | signal) vs P(target | not signal) and the share of rows with the signal."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.join(os.path.dirname(HERE), "2026-11-29-top7-study")
R = [json.loads(l) for l in open(os.path.join(HERE, "fluid_sides.jsonl"))]
S = {(j["gid"], j["seat"]): j for j in map(json.loads, open(os.path.join(TOP, "sides.jsonl")))}
R = [r for r in R if r["map"] != "oresund" and (r["gid"], r["seat"]) in S]
print("rows", len(R))


def s80(r, k):
    return (r.get("seen80") or {}).get(k, 0)


def fs(r, k):
    return r["first_seen"][k]


HIT = lambda r: r["onset_r"] is not None and r["onset_r"] <= 400  # noqa: E731
ECO = lambda r: (r["opp_side"]["ti_coll200"] or 0) >= 700  # noqa: E731
SIG = [
    ("turret seen by r80", lambda r: s80(r, "sentinel") + s80(r, "gunner") > 0),
    ("turret seen by r50", lambda r: (r.get("seen50") or {}).get("sentinel", 0) + (r.get("seen50") or {}).get("gunner", 0) > 0),
    ("O builder on my side by r15", lambda r: fs(r, "builder_own_side") is not None and fs(r, "builder_own_side") <= 15),
    ("O spike near my core/lines by r20", lambda r: fs(r, "spike_near") is not None and fs(r, "spike_near") <= 20),
    ("O spikes near me >= 4 by r80", lambda r: (r.get("spike_near80") or 0) >= 4),
    ("my line losses >= 8 by r80", lambda r: (r.get("my_line_losses80") or 0) >= 8),
    (">= 3 O builders at once on my side", lambda r: (r.get("b_own_side_max80") or 0) >= 3),
    ("launcher seen by r80", lambda r: s80(r, "launcher") > 0),
    ("O harvesters seen >= 3 by r80", lambda r: s80(r, "harvester") >= 3),
    ("no O spike near me by r80", lambda r: (r.get("spike_near80") or 0) == 0),
]


def p(xs, f):
    return "%3d%% (n=%3d)" % (round(100 * sum(1 for x in xs if f(x)) / len(xs)), len(xs)) if xs else "   -        "


print("\n== S1. signal -> P(HIT), P(ECO) with / without the signal")
print("%-36s %6s  %-14s %-14s  %-14s %-14s" % ("signal", "share", "HIT|sig", "HIT|not", "ECO|sig", "ECO|not"))
for name, f in SIG:
    a = [r for r in R if f(r)]
    b = [r for r in R if not f(r)]
    print("%-36s %5d%%  %-14s %-14s  %-14s %-14s" % (name, round(100 * len(a) / len(R)), p(a, HIT), p(b, HIT), p(a, ECO), p(b, ECO)))

# answers: T's own posture proxies, from top7 sides.jsonl
GUARD150 = lambda r: any(S[(r["gid"], r["seat"])][k]["first_r"] is not None and S[(r["gid"], r["seat"])][k]["first_r"] <= 150  # noqa: E731
                         for k in ("sentinel", "gunner"))
CONN200 = lambda r: ((S[(r["gid"], r["seat"])]["flow"].get("200") or {}).get("conn_ti") or 0)  # noqa: E731
RUSH = lambda r: s80(r, "sentinel") + s80(r, "gunner") > 0  # noqa: E731
print("\n== S2. answers by opponent signal (T's win share; T = top-7 or us)")
print("O typed rush (turret seen by r80): T built own gunner/sentinel by r150?")
for g in (True, False):
    q = [r for r in R if RUSH(r) and GUARD150(r) == g]
    print("   own turret by r150 = %-5s win %s" % (g, p(q, lambda r: r["won"])))
print("O not rush: T built own gunner/sentinel by r150?")
for g in (True, False):
    q = [r for r in R if not RUSH(r) and GUARD150(r) == g]
    print("   own turret by r150 = %-5s win %s" % (g, p(q, lambda r: r["won"])))
print("O not rush: T's connected Ti harvesters at r200 (graphfeat)")
for lo, hi in ((0, 0), (1, 2), (3, 4), (5, 99)):
    q = [r for r in R if not RUSH(r) and lo <= CONN200(r) <= hi]
    print("   conn200 %d-%-2d win %s" % (lo, hi, p(q, lambda r: r["won"])))
print("O rush: T's connected Ti harvesters at r200")
for lo, hi in ((0, 0), (1, 2), (3, 99)):
    q = [r for r in R if RUSH(r) and lo <= CONN200(r) <= hi]
    print("   conn200 %d-%-2d win %s" % (lo, hi, p(q, lambda r: r["won"])))

print("\n== S3. our rows only (T = us): signals and outcome")
U = [r for r in R if r["team"] == "us"]
for name, f in SIG:
    a = [r for r in U if f(r)]
    print("%-36s with: %s win %s" % (name, "%2d" % len(a), p(a, lambda r: r["won"])))
