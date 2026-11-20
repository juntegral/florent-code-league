#!/usr/bin/env python3
"""Independent recomputation of experiments/2026-11-20-judge verdicts from rows.jsonl (does NOT import judge.py or
situations.py). Exact two-sided sign-flip p (meet-in-the-middle over all 2^n sign patterns), Holm over every
(cell, alt, metric) test, t intervals with an exact t quantile, the report's verdict rules, and a power check of
'worse on none' for the spike cell.
  python3 -I experiments/2026-11-20-judge-review/stats/recompute.py"""
import bisect, itertools, json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
J = os.path.join(HERE, "..", "..", "2026-11-20-judge")
JUDGED = {"d_conn": (1, 0.5), "ti_share": (1, 0.03), "d_core": (1, 10.0), "losses": (-1, 0.5), "d_enemy_core": (-1, 10.0)}
SPIKE = "spike_chain_core<r80"
SCALE = {"ti_share": 10000}          # ti_share is rounded to 4 decimals: integer-scale it for exact sums


def rd(p):
    return [json.loads(l) for l in open(os.path.join(J, p)) if l.strip()]


def half_sums(xs):
    out = []
    for signs in itertools.product((1, -1), repeat=len(xs)):
        out.append(sum(s * x for s, x in zip(signs, xs)))
    return sorted(out)


def signflip_exact(d):
    """d: list of ints. Two-sided p = #{patterns: |sum| >= |obs|} / 2^n, ties count as extreme."""
    n = len(d)
    if n == 0:
        return 1.0
    obs = abs(sum(d))
    if obs == 0:
        return 1.0
    a, b = d[: n // 2], d[n // 2:]
    A, B = half_sums(a), half_sums(b)
    cnt = 0
    for s in A:
        # count t in B with s + t >= obs  or  s + t <= -obs
        cnt += len(B) - bisect.bisect_left(B, obs - s)
        cnt += bisect.bisect_right(B, -obs - s)
    return cnt / float(len(A) * len(B))


def holm(ps):
    idx = sorted(range(len(ps)), key=lambda i: ps[i])
    out, run, m = [None] * len(ps), 0.0, len(ps)
    for rank, i in enumerate(idx):
        run = max(run, min(1.0, (m - rank) * ps[i]))
        out[i] = run
    return out


def t_cdf(t, df, steps=4000):
    # Simpson integration of the t density from 0 to |t|
    c = math.exp(math.lgamma((df + 1) / 2.0) - math.lgamma(df / 2.0)) / math.sqrt(df * math.pi)
    f = lambda x: c * (1 + x * x / df) ** (-(df + 1) / 2.0)
    x = abs(t)
    h = x / steps
    s = f(0) + f(x) + sum((4 if k % 2 else 2) * f(k * h) for k in range(1, steps))
    area = s * h / 3.0
    return 0.5 + area if t >= 0 else 0.5 - area


def t975(df):
    lo, hi = 1.0, 20.0
    for _ in range(80):
        mid = (lo + hi) / 2
        if t_cdf(mid, df) < 0.975:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def phi_inv(p):
    lo, hi = -10.0, 10.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if 0.5 * (1 + math.erf(mid / math.sqrt(2))) < p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def main():
    rows = rd("rows.jsonl")
    V = dict(((v["cell"], v["alt"]), v) for v in rd("verdicts.jsonl"))
    cells = dict((c["cell"], c) for c in json.load(open(os.path.join(J, "cells_chosen.json"))))
    by = {}
    for r in rows:
        by.setdefault((r["cell"], r["alt"]), []).append(r)
    # ---- pairing checks
    issues = []
    for (cell, alt), rs in by.items():
        gids = [r["gid"] for r in rs]
        if len(gids) != len(set(gids)):
            issues.append("duplicate gid in %s/%s" % (cell, alt))
        want = dict((g, R) for g, R in cells[cell]["games"])
        for r in rs:
            if want.get(r["gid"]) != r["R"]:
                issues.append("R mismatch %s %s %s" % (cell, r["gid"], r["R"]))
            if r["base"]["h"] != 25 or r["alt_m"]["h"] != 25:
                issues.append("h != 25: %s %s %s base %s alt %s" % (cell, alt, r["gid"], r["base"]["h"], r["alt_m"]["h"]))
    # same baseline measures across alternatives for a given (gid, R)
    base = {}
    for r in rows:
        k = (r["gid"], r["R"])
        b = json.dumps(r["base"], sort_keys=True)
        if base.setdefault(k, b) != b:
            issues.append("baseline differs across rows for %s" % (k,))
    # baselines in branches.jsonl
    br = rd("branches.jsonl")
    bb = [o for o in br if o["alt"] == "none"]
    print("branches: %d total, %d baselines, reproduced %d, exit!=0 %d, error %d" % (
        len(br), len(bb), sum(1 for o in bb if o.get("reproduced")), sum(1 for o in br if o.get("exit")),
        sum(1 for o in br if "error" in o)))
    for r in rows:
        o = [x for x in bb if x["gid"] == r["gid"] and x["R"] == r["R"]]
        if len(o) != 1 or json.dumps(o[0]["m"], sort_keys=True) != json.dumps(r["base"], sort_keys=True):
            issues.append("row baseline != branches baseline %s %s" % (r["gid"], r["R"]))
            break
    print("pairing issues: %d %s" % (len(issues), issues[:5]))
    # ---- tests
    tests, res = [], {}
    for (cell, alt), rs in sorted(by.items()):
        res[(cell, alt)] = {}
        for k, (sign, margin) in JUDGED.items():
            sc = SCALE.get(k, 1)
            di = [int(round(sign * (r["alt_m"][k] - r["base"][k]) * sc)) for r in rs]
            d = [x / float(sc) for x in di]
            n = len(d)
            m = sum(d) / n
            sd = math.sqrt(sum((x - m) ** 2 for x in d) / (n - 1)) if n > 1 else 0.0
            t = t975(n - 1)
            res[(cell, alt)][k] = {"n": n, "mean": m, "sd": sd, "lo": m - t * sd / math.sqrt(n),
                                   "hi": m + t * sd / math.sqrt(n), "t": t, "p": signflip_exact(di), "margin": margin,
                                   "d": d}
            tests.append(((cell, alt), k))
    adj = holm([res[c][k]["p"] for c, k in tests])
    for (c, k), q in zip(tests, adj):
        res[c][k]["p_holm"] = q
    print("tests in Holm family: %d (cells %d x alts)" % (len(tests), len(set(c for c, _ in res))))
    # ---- verdicts with the report's rules
    mism = []
    cnt = {}
    for c, ms in res.items():
        n = list(ms.values())[0]["n"]
        better = [k for k, s in ms.items() if s["p_holm"] < 0.05 and s["mean"] > 0]
        worse = [k for k, s in ms.items() if s["p_holm"] < 0.05 and s["mean"] < 0]
        equal = all(-s["margin"] <= s["lo"] and s["hi"] <= s["margin"] for s in ms.values())
        if n < 5:
            v = "undetermined"
        elif better and not worse:
            v = "mistake"
        elif worse and not better:
            v = "good"
        elif equal:
            v = "no difference"
        else:
            v = "undetermined"
        cnt[v] = cnt.get(v, 0) + 1
        if v != V[c]["verdict"]:
            mism.append((c, V[c]["verdict"], v))
    print("my verdict counts: %s" % cnt)
    print("verdict mismatches vs verdicts.jsonl: %d" % len(mism))
    for x in mism:
        print("  MISMATCH %s: judge=%s mine=%s" % x)
    # ---- spike cell detail
    zb = phi_inv(0.8)
    za = phi_inv(1 - 0.05 / (2 * len(tests)))
    print("\nspike cell (n games, exact sign-flip p, Holm; judge's values in brackets)")
    for alt in ("local_guard", "home_clear", "audit_noidle", "narrow", "lean"):
        ms = res[(SPIKE, alt)]
        jv = V[(SPIKE, alt)]
        print("%s: judge verdict %s" % (alt, jv["verdict"]))
        for k, s in ms.items():
            js = jv["metrics"][k]
            mdd = (za + zb) * s["sd"] / math.sqrt(s["n"]) if s["sd"] > 0 else 0.0
            print("  %-12s n %d mean %+.4f [judge %+.4f] CI %+.4f..%+.4f (t %.3f) [judge %+.4f..%+.4f] sd %.4f "
                  "p_exact %.3g [judge MC %.3g] holm %.3g [judge %.3g] | min worsening detectable at 80%% power "
                  "(Bonferroni z %.2f) %.4f vs margin %.4g; CI lower bound beyond -margin: %s" % (
                      k, s["n"], s["mean"], js["mean"], s["lo"], s["hi"], s["t"], js["lo"], js["hi"], s["sd"], s["p"],
                      js["p"], s["p_holm"], js["p_holm"], za, mdd, s["margin"], s["lo"] < -s["margin"]))
        if alt in ("local_guard", "home_clear"):
            L = ms["losses"]["d"]
            print("  losses diffs (base - alt, + = alt fewer losses): %s; positive %d, zero %d, negative %d" % (
                sorted(L), sum(1 for x in L if x > 0), sum(1 for x in L if x == 0), sum(1 for x in L if x < 0)))
            T = ms["ti_share"]["d"]
            print("  ti_share diffs (alt - base): positive %d, zero %d, negative %d; min %+.4f" % (
                sum(1 for x in T if x > 0), sum(1 for x in T if x == 0), sum(1 for x in T if x < 0), min(T)))
    # leave-one-out robustness of the losses mean
    for alt in ("local_guard", "home_clear"):
        L = res[(SPIKE, alt)]["losses"]["d"]
        loo = [(sum(L) - x) / (len(L) - 1) for x in L]
        print("%s losses leave-one-out mean range %.3f..%.3f" % (alt, min(loo), max(loo)))
    # t-table gap in judge.py: df 21-24 and 26-29
    print("\nt975 exact vs judge table: df22 %.4f (judge 2.060), df26 %.4f (judge 2.042), df40 %.4f (judge 1.96)" % (
        t975(22), t975(26), t975(40)))


if __name__ == "__main__":
    main()
