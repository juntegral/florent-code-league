#!/usr/bin/env python3
"""POST-HOC (not pre-registered; exploratory only): in the spike cell, paired per-game differences (alt - baseline) of
our chain placements and of net chain stock change (placed - killed) over (R, R+25], from spike_losses.json, with the
exact sign-flip p (single test, no multiplicity correction). Also: share of the losses reduction that coincides with
games where the alternative placed fewer chain pieces.
  python3 -I experiments/2026-11-20-judge-review/stats/posthoc_exposure.py"""
import bisect, itertools, json, math, os

HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(os.path.join(HERE, "spike_losses.json")))


def p_exact(d):
    obs = abs(sum(d))
    if obs == 0:
        return 1.0
    a, b = d[: len(d) // 2], d[len(d) // 2:]
    A = sorted(sum(s * x for s, x in zip(sg, a)) for sg in itertools.product((1, -1), repeat=len(a)))
    B = sorted(sum(s * x for s, x in zip(sg, b)) for sg in itertools.product((1, -1), repeat=len(b)))
    c = 0
    for s in A:
        c += len(B) - bisect.bisect_left(B, obs - s) + bisect.bisect_right(B, -obs - s)
    return c / float(len(A) * len(B))


def g(res, fld, kinds):
    return sum(res[fld].get(k, 0) for k in kinds)


for alt in ("local_guard", "home_clear"):
    print("==", alt, "n", len(D))
    for name, f in (
            ("chain placed (conveyor+harvester)", lambda r: g(r, "placed", ("conveyor", "harvester"))),
            ("harvesters placed", lambda r: g(r, "placed", ("harvester",))),
            ("chain killed (conveyor+harvester)", lambda r: g(r, "loss_by_kind", ("conveyor", "harvester"))),
            ("net chain stock (placed - killed)", lambda r: g(r, "placed", ("conveyor", "harvester")) -
             g(r, "loss_by_kind", ("conveyor", "harvester"))),
            ("net harvester stock (placed - killed)", lambda r: g(r, "placed", ("harvester",)) -
             g(r, "loss_by_kind", ("harvester",))),
            ("spikes placed", lambda r: g(r, "placed", ("spike",))),
            ("losses (all kinds)", lambda r: r["losses"])):
        d = [f(x["res"][alt]) - f(x["res"]["none"]) for x in D]
        n = len(d)
        m = sum(d) / float(n)
        sd = math.sqrt(sum((v - m) ** 2 for v in d) / (n - 1))
        print("  %-40s mean diff %+.3f sd %.3f  (+%d / 0:%d / -%d)  exact sign-flip p %.3g" % (
            name, m, sd, sum(1 for v in d if v > 0), sum(1 for v in d if v == 0), sum(1 for v in d if v < 0), p_exact(d)))
    # losses reduction vs placement reduction
    lr = [x["res"]["none"]["losses"] - x["res"][alt]["losses"] for x in D]
    pr = [g(x["res"]["none"], "placed", ("conveyor", "harvester")) - g(x["res"][alt], "placed", ("conveyor", "harvester"))
          for x in D]
    tot = sum(lr)
    fewer = sum(l for l, p in zip(lr, pr) if p > 0)
    mx, my = sum(lr) / len(lr), sum(pr) / len(pr)
    cov = sum((a - mx) * (b - my) for a, b in zip(lr, pr))
    corr = cov / math.sqrt(sum((a - mx) ** 2 for a in lr) * sum((b - my) ** 2 for b in pr))
    print("  losses reduction total %d; of it in games where the alternative placed fewer chain pieces: %d; "
          "Pearson r(loss reduction, placement reduction) %.3f" % (tot, fewer, corr))
