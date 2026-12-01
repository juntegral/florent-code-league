"""Head-to-head game wins among the top-7 (and us) in games_index.jsonl (current versions, allowed maps only), with win conditions.
Usage: python3 -I experiments/2026-11-29-top7-study/h2h.py"""
import collections
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
w = collections.Counter()
cond = collections.defaultdict(collections.Counter)
tot = collections.Counter()
for l in open(os.path.join(HERE, "games_index.jsonl")):
    g = json.loads(l)
    if g["winner_side"] not in ("A", "B"):
        continue
    W = g[g["winner_side"]]["name"]
    L = g["B" if g["winner_side"] == "A" else "A"]["name"]
    w[(W, L)] += 1
    tot[W] += 1
    cond[W][g["win_condition"]] += 1
    tot[L] += 0
names = sorted(tot, key=lambda n: -sum(w[(n, m)] for m in tot) / max(1, sum(w[(n, m)] + w[(m, n)] for m in tot)))
print("row beats column (games)")
print("%-14s" % "" + "".join("%9s" % n[:8] for n in names) + "   total   win conditions of wins")
for a in names:
    ww = sum(w[(a, b)] for b in names)
    ll = sum(w[(b, a)] for b in names)
    print("%-14s" % a[:14] + "".join("%9s" % ("%d-%d" % (w[(a, b)], w[(b, a)]) if a != b else "") for b in names) +
          "  %3d-%-3d %s" % (ww, ll, dict(cond[a])))
