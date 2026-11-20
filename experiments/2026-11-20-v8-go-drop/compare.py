#!/usr/bin/env python3
"""GO occurrence: v8's one band pass against v4d's (submission 5) three band passes, game for game.
Input: gate.jsonl (decoded, non-held-out combat band games), ops/results.jsonl (completed_at per match, seat per game).
Prints: GO per v5 pass (pass = the k-th v5 band match against that opponent, in completed_at order); per (opponent, map)
the v5 GO rate and v8's outcome; the expected v8 GO count under v5's per-pair rates and the Poisson-binomial
probability of <= the observed count; the same restricted to v5 games played in v8's seat; GO by seat; Fisher's exact
test of v5 vs v8 pooled. Usage: python3 -I experiments/2026-11-20-v8-go-drop/compare.py"""
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))


def pbinom_le(ps, k):
    """P(sum of Bernoulli(ps) <= k)."""
    dist = [1.0]
    for p in ps:
        nd = [0.0] * (len(dist) + 1)
        for i, q in enumerate(dist):
            nd[i] += q * (1 - p)
            nd[i + 1] += q * p
        dist = nd
    return sum(dist[:k + 1])


def fisher_two_sided(a, b, c, d):
    """2x2 [[a, b], [c, d]]: two-sided p (sum of tables no more probable than the observed one)."""
    n1, n2, m = a + b, c + d, a + c
    N = n1 + n2

    def pr(x):
        return math.comb(n1, x) * math.comb(n2, m - x) / math.comb(N, m)
    p0 = pr(a)
    lo, hi = max(0, m - n2), min(n1, m)
    return sum(pr(x) for x in range(lo, hi + 1) if pr(x) <= p0 * (1 + 1e-9))


def main():
    g = [json.loads(x) for x in open(os.path.join(HERE, "gate.jsonl")) if x.strip()]
    res = {}
    for x in open(os.path.join(ROOT, "ops", "results.jsonl")):
        if x.strip():
            r = json.loads(x)
            res[r["match_id"]] = r
    # pass index per v5 match
    v5m = sorted(set((x["opponent"], res[x["match_id"]]["completed_at"], x["match_id"]) for x in g if x["our_version"] == 5))
    pidx = {}
    for opp in set(o for o, _, _ in v5m):
        for i, (_, _, mid) in enumerate(sorted(t for t in v5m if t[0] == opp)):
            pidx[mid] = i + 1
    print("v5 GO per pass (pass k = k-th v5 band match vs each opponent, completed_at order):")
    for k in (1, 2, 3):
        ps = [x for x in g if x["our_version"] == 5 and pidx.get(x["match_id"]) == k]
        print("  pass %d: GO %d / %d   seats %s" % (k, sum(1 for x in ps if x["go"] is not None), len(ps),
                                                    sorted(set((x["opponent"][:10], x["seat"]) for x in ps))))
    v8 = [x for x in g if x["our_version"] == 8]
    print("  v8 pass: GO %d / %d" % (sum(1 for x in v8 if x["go"] is not None), len(v8)))
    print()
    ps_all, ps_seat, obs, obs_seat = [], [], 0, 0
    sm_seat = []
    n_seat_pairs = 0
    lines = []
    for x in sorted(v8, key=lambda x: (x["opponent"], x["map"])):
        same = [y for y in g if y["our_version"] == 5 and y["opponent"] == x["opponent"] and y["map"] == x["map"]]
        if not same:
            continue
        rate = sum(1 for y in same if y["go"] is not None) / len(same)
        ps_all.append(rate)
        obs += x["go"] is not None
        ss = [y for y in same if y["seat"] == x["seat"]]
        sr = None
        if ss:
            sr = sum(1 for y in ss if y["go"] is not None) / len(ss)
            ps_seat.append(sr)
            sm_seat.append((sum(1 for y in ss if y["go"] is not None) + 1) / (len(ss) + 2))
            obs_seat += x["go"] is not None
            n_seat_pairs += 1
        lines.append("  %-22s %-9s v5 GO %d/%d (same seat %s) | v8 %s seat %s" % (
            x["opponent"], x["map"], sum(1 for y in same if y["go"] is not None), len(same),
            "%d/%d" % (sum(1 for y in ss if y["go"] is not None), len(ss)) if ss else "none",
            "GO" if x["go"] is not None else "--", x["seat"]))
    print("per (opponent, map):")
    print("\n".join(lines))
    print()
    print("all pairs: v8 observed GO %d of %d, expected under v5 per-pair rates %.2f, P(<= observed) = %.3f" % (
        obs, len(ps_all), sum(ps_all), pbinom_le(ps_all, obs)))
    print("same-seat v5 games only: v8 observed GO %d of %d pairs, expected %.2f, P(<= observed) = %.3f" % (
        obs_seat, n_seat_pairs, sum(ps_seat), pbinom_le(ps_seat, obs_seat)))
    # degenerate when a v5 rate is 0 or 1 (one v8 miss on a 3/3 pair gives P = 0); smoothed rates (k+1)/(n+2) instead
    sm = []
    for x in v8:
        same = [y for y in g if y["our_version"] == 5 and (y["opponent"], y["map"]) == (x["opponent"], x["map"])]
        if same:
            sm.append((sum(1 for y in same if y["go"] is not None) + 1) / (len(same) + 2))
    print("smoothed (k+1)/(n+2) per-pair rates: expected %.2f, P(<= %d) = %.3f" % (sum(sm), obs, pbinom_le(sm, obs)))
    print("smoothed same-seat rates: expected %.2f of %d, P(<= %d) = %.3f" % (sum(sm_seat), len(sm_seat), obs_seat,
                                                                           pbinom_le(sm_seat, obs_seat)))
    # v8 as a fourth pass: GO count on the (opponent, map) pairs present in every v5 pass and in v8
    full = None
    for k in (1, 2, 3):
        s = set((y["opponent"], y["map"]) for y in g if y["our_version"] == 5 and pidx.get(y["match_id"]) == k)
        full = s if full is None else full & s
    full &= set((x["opponent"], x["map"]) for x in v8)
    cnt = []
    for k in (1, 2, 3):
        cnt.append(sum(1 for y in g if y["our_version"] == 5 and pidx.get(y["match_id"]) == k and
                       (y["opponent"], y["map"]) in full and y["go"] is not None))
    c8 = sum(1 for x in v8 if (x["opponent"], x["map"]) in full and x["go"] is not None)
    print("on the %d pairs present in all four passes: GO v5 pass1 %d, pass2 %d, pass3 %d, v8 %d" % (len(full), cnt[0],
                                                                                                  cnt[1], cnt[2], c8))
    flips = sum(1 for x in v8 for _ in [0]
                if 0 < sum(1 for y in g if y["our_version"] == 5 and (y["opponent"], y["map"]) == (x["opponent"], x["map"])
                           and y["go"] is not None) < sum(1 for y in g if y["our_version"] == 5 and
                                                          (y["opponent"], y["map"]) == (x["opponent"], x["map"])))
    print("pairs where v5's own passes disagree on GO (some GO, some not): %d of %d" % (flips, len(v8)))
    print()
    for v in (5, 8):
        for s in "AB":
            vs = [x for x in g if x["our_version"] == v and x["seat"] == s]
            print("v%d seat %s: GO %d / %d" % (v, s, sum(1 for x in vs if x["go"] is not None), len(vs)))
    a = sum(1 for x in g if x["our_version"] == 5 and x["go"] is not None)
    b = sum(1 for x in g if x["our_version"] == 5) - a
    c = sum(1 for x in v8 if x["go"] is not None)
    d = len(v8) - c
    print("pooled: v5 %d/%d (%.3f), v8 %d/%d (%.3f); Fisher two-sided p = %.3f" % (a, a + b, a / (a + b), c, c + d,
                                                                                 c / (c + d), fisher_two_sided(a, b, c, d)))
    # the same pooled test on the 68-game v5 subset quoted in the task (44/68): passes 1-2? report what links_band_baseline used
    print("Fisher on the task's quoted counts 44/68 vs 19/36: p = %.3f" % fisher_two_sided(44, 24, 19, 17))


if __name__ == "__main__":
    main()
