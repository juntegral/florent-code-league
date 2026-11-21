#!/usr/bin/env python3
"""Is v11's Big O drop beyond block-level noise? Counts on the band blocks only (games_v11.games(): no held-out game, no
sealed map). Null model "v11 plays like the baseline": each Big O combat map is a Bernoulli with the baseline's win rate on
that block. (a) v4d's 5 games per block; (b) v4d + v10 pooled (6 per block). P(wins <= observed) by exact enumeration
(Poisson binomial). (c) The exact sign-flip test on the nonzero block differences of compare_5_10.txt (Big O rows:
dd = d_B - d_A) and of compare_9_10.txt. (d) For reference: the repeat flip rate of docs/ticket-method.md (11.7% of game
pairs in one block differ: experiments/2026-11-21-ticket-method/power/power.txt section B) and the K10 false-alarm rate
under no effect (0.13-0.17 with 6-9 opponents: section L).
  python3 -I experiments/2026-11-21-v11-server/bigo_noise.py > bigo_noise.txt"""
import itertools
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import games_v11  # noqa: E402

G = [g for g in games_v11.games() if g["opponent"] == "Big O" and g["map"] != "oresund"]
maps = sorted(set(g["map"] for g in G))


def rate(vs):
    out = {}
    for m in maps:
        xs = [g for g in G if g["map"] == m and g["version"] in vs]
        out[m] = (sum(1 for g in xs if g["won"]), len(xs))
    return out


def pb_le(ps, k):
    tot = 0.0
    for bits in itertools.product((0, 1), repeat=len(ps)):
        if sum(bits) <= k:
            p = 1.0
            for b, q in zip(bits, ps):
                p *= q if b else 1 - q
            tot += p
    return tot


obs = {v: {m: [g["won"] for g in G if g["map"] == m and g["version"] == v] for m in maps} for v in (10, 9)}
for v in (10, 9):
    print("%s Big O combat: %s -> %d wins of %d" % (games_v11.NAME[v], {m: obs[v][m] for m in maps},
                                                     sum(sum(x) for x in obs[v].values()), sum(len(x) for x in obs[v].values())))
for name, vs in (("v4d (5 per block)", (5,)), ("v4d + v10 pooled", (5, 9))):
    r = rate(vs)
    ps = [r[m][0] / float(r[m][1]) for m in maps]
    print("null = %s: per-block rates %s; expected wins %.2f" % (name, {m: "%d/%d" % r[m] for m in maps}, sum(ps)))
    for v in (10, 9):
        if v in vs:
            continue
        k = sum(sum(x) for x in obs[v].values())
        print("   P(%s wins <= %d | null) = %.3f" % (games_v11.NAME[v], k, pb_le(ps, k)))
# (c) sign-flip on nonzero block dd
for fn, lab in (("compare_5_10.txt", "v11 vs v4d"), ("compare_9_10.txt", "v11 vs v10")):
    dd = []
    for l in open(os.path.join(HERE, fn)):
        p = l.split()
        if len(p) >= 7 and p[0] == "Big" and p[1] == "O":
            dd.append(round(float(p[4]) - float(p[3]), 3))
    nz = [x for x in dd if abs(x) > 1e-9]
    m = sum(dd) / len(dd)
    cnt = 0
    for s in itertools.product((1, -1), repeat=len(nz)):
        if sum(a * b for a, b in zip(s, nz)) / len(dd) <= m + 1e-12:
            cnt += 1
    print("%s: Big O block dd %s, mean %.3f; exact sign-flip one-sided P(mean <= observed) = %d/%d = %.3f" % (
        lab, dd, m, cnt, 2 ** len(nz), cnt / float(2 ** len(nz))))
print("reference: repeat flip rate 0.117 per game pair (power.txt B); K10 false alarm 0.13-0.17 (power.txt L); per-opponent"
      " MDE80 0.398 with one ticket (power.txt I)")
# (e) the BASE question (shared by v10 and v11): both together against v4d's per-block rates
r = rate((5,))
ps = [r[m][0] / float(r[m][1]) for m in maps]
k = sum(sum(obs[v][m]) for v in (10, 9) for m in maps)
print("v10 + v11 together: %d wins of 12; P(<= %d | v4d rates, two games a block) = %.3f; expected %.2f" % (
    k, k, pb_le(ps + ps, k), 2 * sum(ps)))
