#!/usr/bin/env python3
"""extra counts for the README: opportunity frequencies split by oresund (the pit map) vs the other maps; first-offence timing
of O/T; the bot-copy opportunity for B (non-oresund) from rows_*.jsonl.gz."""
import gzip
import json
import os
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__))
rows = [json.loads(l) for g_ in "ab" for l in gzip.open(os.path.join(HERE, "rows_%s.jsonl.gz" % g_), "rt")]
O = [r for r in rows if r["group"] == "a" and not r["is_us"]]
U = [r for r in rows if r["group"] == "a" and r["is_us"]]
T = [r for r in rows if r["group"] == "b"]


def pct(a, b):
    return "%.0f%% (%d/%d)" % (100.0 * a / b, a, b) if b else "-"


def offr(r, R):
    return any(s["contact_at_birth"] and s["b"] <= R for s in r["spikes"])


for name, S in (("U", U), ("O", O), ("T", T)):
    for tag, f in (("oresund", lambda r: r["map"] == "oresund"), ("other maps", lambda r: r["map"] != "oresund")):
        X = [r for r in S if f(r)]
        print(name, tag, "sides", len(X), "OFF<=100", pct(sum(offr(r, 100) for r in X), len(X)), "OFF<=150", pct(sum(offr(r, 150) for r in X), len(X)),
              "OFF<=300", pct(sum(offr(r, 300) for r in X), len(X)), "pulse>=10 (end)", pct(sum(len(r["rebuilds"]) >= 10 for r in X), len(X)),
              "pulse>=10 (<=300)", pct(sum(sum(1 for x in r["rebuilds"] if x["d"] <= 300) >= 10 for r in X), len(X)))
# opportunity A: non-oresund O sides with an enemy (O's own) harvester with a free ring tile at r100 / r150
for R in ("50", "100", "150"):
    X = [r for r in O if r["map"] != "oresund" and R in r["ring_of_this_side"]]
    print("O non-oresund r%s: sides with >=1 harvester with a free ring tile" % R, pct(sum(r["ring_of_this_side"][R]["free1"] >= 1 for r in X), len(X)),
          "mean such harvesters %.2f" % (sum(r["ring_of_this_side"][R]["free1"] for r in X) / len(X)))
# offensive spikes of O per game vs our harvester exposure (on non-oresund, up to r150)
X = [r for r in O if r["map"] != "oresund"]
print("O non-oresund offensive spikes <=150 per side %.2f, total per side %.2f" % (sum(sum(1 for s in r["spikes"] if s["contact_at_birth"] and s["b"] <= 150) for r in X) / len(X),
      sum(sum(1 for s in r["spikes"] if s["contact_at_birth"]) for r in X) / len(X)))
# our harvesters killed by their spikes (U rows' defender is O; use O rows' dcause which counts our harvester deaths)
tot = Counter()
for r in X:
    for c, rr in r["dcause"]["harvester"].items():
        tot[c] += sum(1 for d in rr if d <= 150)
print("our harvesters dead by r150 on non-oresund games, by cause:", dict(tot))
tot = Counter()
for r in [r for r in T if r["map"] != "oresund"]:
    for c, rr in r["dcause"]["harvester"].items():
        tot[c] += sum(1 for d in rr if d <= 150)
print("T harvesters dead by r150 on non-oresund games, by cause:", dict(tot))
# our pulse on dovre late
print("U pulse sides on dovre first rounds", sorted(min(x["d"] for x in r["rebuilds"]) for r in U if r["map"] == "dovre" and r["rebuilds"])[:12])
print("EXIT 0")
