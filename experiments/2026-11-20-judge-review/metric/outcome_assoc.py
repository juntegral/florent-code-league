#!/usr/bin/env python3
"""Metric-validity check for the judge's 25-round window metrics (experiments/2026-11-20-judge).

Question: in recorded SERVER games, does "our entity losses over (R, R+25]" relate to the final game outcome, and how
does it compare with ti_share, d_conn, d_core over the same window?

Games: the situations corpus (experiments/2026-11-20-situations/games.jsonl), status "decoded", re-checked here with
tools/replay/holdout.py Holdout.why (a held-out game is skipped and only counted). Version 5 (= bots/v4d) is primary;
versions 3, 6, 7 are a robustness set.
Anchors R per game: first spike_chain_core round (any round; "spike" and "spike<80"), the corpus' first-round fields
(threat_near, chain_cut, core_hit, enemy_in_half), and fixed rounds 25, 50, 100, 200. A window counts only when it is
full (R + 25 <= last round).
Window measures: tools/replay/judge.py window() (same code, imported), seat = the corpus' seat.
Outcome: won (corpus), final titanium margin (ours - theirs, titanium_collected at the last decoded round).
Statistics (standard library): AUC = P(metric of a won game is better than of a lost game) + 0.5 ties, oriented so that
"better" is the judge's direction (losses lower, others higher); two-sided permutation p (5000 label shuffles, seed 1);
the same AUC restricted to (won, lost) pairs of the same opponent (opponent-stratified, permutation within opponent);
Spearman rho with the final titanium margin.
  python3 -I experiments/2026-11-20-judge-review/metric/outcome_assoc.py [--workers 2] > outcome_assoc.txt"""
import argparse
import json
import multiprocessing as mp
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402
import holdout  # noqa: E402
import judge  # noqa: E402

GAMES = os.path.join(ROOT, "experiments", "2026-11-20-situations", "games.jsonl")
REPLAYS = judge.REPLAYS
METRICS = (("losses", -1), ("ti_share", 1), ("d_conn", 1), ("d_core", 1))
FIXED = (25, 50, 100, 200)


def anchors(g):
    a = {}
    sp = [s["round"] for s in g.get("spike_chain_core") or []]
    if sp:
        a["spike"] = min(sp)
        if min(sp) < 80:
            a["spike<80"] = min(sp)
    for k, v in (g.get("first") or {}).items():
        if k != "spike_chain_core" and v is not None:
            a[k] = v
    for r in FIXED:
        a["r%d" % r] = r
    return a


def work(g):
    path = os.path.join(REPLAYS, "%s_game_%s.replay26" % (g["match_id"], g["game"]))
    out = {"gid": g["gid"], "version": g["version"], "opponent": g["opponent"], "won": g["won"],
           "win_condition": g["win_condition"], "map": g["map"]}
    if not os.path.exists(path):
        out["error"] = "missing replay"
        return out
    D = decode.decode(path)
    rows = D["rounds"]
    last = len(rows) - 1
    us = g["seat"]
    them = "B" if us == "A" else "A"
    out["final_margin"] = rows[last][us]["titanium_collected"] - rows[last][them]["titanium_collected"]
    out["last"] = last
    w = {}
    done = {}
    for name, R in sorted(anchors(g).items()):
        if R + judge.H > last:
            continue
        if R not in done:
            done[R] = judge.window(path, us, R)
        w[name] = dict(done[R], R=R)
    out["w"] = w
    return out


def auc(xs_won, xs_lost):
    if not xs_won or not xs_lost:
        return None
    s = 0.0
    for a in xs_won:
        for b in xs_lost:
            s += 1.0 if a > b else (0.5 if a == b else 0.0)
    return s / (len(xs_won) * len(xs_lost))


def strat_auc(items):
    """items: list of (opponent, won, value). AUC over (won, lost) pairs of the same opponent."""
    by = {}
    for o, wn, v in items:
        by.setdefault(o, ([], []))[0 if wn else 1].append(v)
    s = n = 0.0
    for wv, lv in by.values():
        for a in wv:
            for b in lv:
                s += 1.0 if a > b else (0.5 if a == b else 0.0)
                n += 1
    return (s / n if n else None), int(n)


def perm_p(items, stat, shuffles=5000, within=False, seed=1):
    obs = stat(items)
    if obs is None:
        return None
    rng = random.Random(seed)
    cnt = 1
    for _ in range(shuffles):
        if within:
            by = {}
            for i, (o, wn, v) in enumerate(items):
                by.setdefault(o, []).append(i)
            lab = [None] * len(items)
            for o, idx in by.items():
                ws = [items[i][1] for i in idx]
                rng.shuffle(ws)
                for i, wv in zip(idx, ws):
                    lab[i] = wv
            sh = [(items[i][0], lab[i], items[i][2]) for i in range(len(items))]
        else:
            ws = [x[1] for x in items]
            rng.shuffle(ws)
            sh = [(x[0], wv, x[2]) for x, wv in zip(items, ws)]
        v = stat(sh)
        if v is not None and abs(v - 0.5) >= abs(obs - 0.5) - 1e-12:
            cnt += 1
    return cnt / float(shuffles + 1)


def rank(xs):
    o = sorted(range(len(xs)), key=lambda i: xs[i])
    r = [0.0] * len(xs)
    i = 0
    while i < len(o):
        j = i
        while j + 1 < len(o) and xs[o[j + 1]] == xs[o[i]]:
            j += 1
        for k in range(i, j + 1):
            r[o[k]] = (i + j) / 2.0 + 1
        i = j + 1
    return r


def spearman(x, y):
    if len(x) < 3:
        return None
    rx, ry = rank(x), rank(y)
    mx, my = sum(rx) / len(rx), sum(ry) / len(ry)
    sxy = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    sx = sum((a - mx) ** 2 for a in rx) ** 0.5
    sy = sum((b - my) ** 2 for b in ry) ** 0.5
    return None if sx == 0 or sy == 0 else sxy / (sx * sy)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--versions", default="5,3,6,7")
    args = ap.parse_args()
    vers = [int(v) for v in args.versions.split(",")]
    H = holdout.Holdout()
    games = []
    skipped = {}
    for l in open(GAMES):
        g = json.loads(l)
        if g.get("version") not in vers or g.get("status") != "decoded":
            continue
        why = H.why(g["match_id"], g["map"], g.get("opponent_id"))
        if why:
            skipped[why] = skipped.get(why, 0) + 1
            continue
        games.append(g)
    print("games per version (decoded, Holdout.why None):",
          {v: sum(1 for g in games if g["version"] == v) for v in vers}, "re-check skipped:", skipped)
    OUT = os.path.join(HERE, "outcome_rows_v%s.jsonl" % args.versions.replace(",", ""))
    if os.path.exists(OUT):
        res = [json.loads(l) for l in open(OUT)]
    else:
        with mp.Pool(min(2, args.workers)) as p:
            res = p.map(work, games, chunksize=2)
        with open(OUT, "w") as f:
            for r in res:
                f.write(json.dumps(r, sort_keys=True) + "\n")
    errs = [r for r in res if r.get("error")]
    print("rows %d, errors %d %s" % (len(res), len(errs), [e["gid"] for e in errs][:5]))
    for vset, label in (([5], "version 5 (v4d)"), ([3, 6, 7], "versions 3, 6, 7 (robustness)")):
        R = [r for r in res if r["version"] in vset and not r.get("error")]
        if not R:
            continue
        print("\n== %s: %d games, won %d" % (label, len(R), sum(r["won"] for r in R)))
        names = sorted({k for r in R for k in r["w"]}, key=lambda k: (k[0] != "s", k))
        print("%-14s %4s %4s | %-8s %6s %7s | %6s %7s %5s | %6s" % ("anchor", "n", "won", "metric", "AUC", "perm p",
                                                                     "AUCopp", "perm p", "pairs", "rho_m"))
        for nm in names:
            S = [r for r in R if nm in r["w"]]
            nw = sum(r["won"] for r in S)
            for m, sgn in METRICS:
                items = [(r["opponent"], r["won"], sgn * r["w"][nm][m]) for r in S]
                a = auc([v for _, wn, v in items if wn], [v for _, wn, v in items if not wn])
                pa = perm_p(items, lambda it: auc([v for _, wn, v in it if wn], [v for _, wn, v in it if not wn]))
                sa, npairs = strat_auc(items)
                ps = perm_p(items, lambda it: strat_auc(it)[0], within=True) if sa is not None else None
                rho = spearman([v for _, _, v in items], [r["final_margin"] for r in S])
                f = lambda x: "  -   " if x is None else "%6.3f" % x  # noqa: E731
                print("%-14s %4d %4d | %-8s %s %s | %s %s %5d | %s" % (nm, len(S), nw, m, f(a), f(pa), f(sa), f(ps),
                                                                     npairs, f(rho)))
        # how big is the measured 4.22-loss effect against the spread of losses between won and lost games?
        for nm in ("spike", "spike<80", "threat_near", "chain_cut", "r50", "r100"):
            S = [r for r in R if nm in r["w"]]
            if not S:
                continue
            lw = [r["w"][nm]["losses"] for r in S if r["won"]]
            ll = [r["w"][nm]["losses"] for r in S if not r["won"]]
            mean = lambda x: sum(x) / len(x) if x else float("nan")  # noqa: E731
            print("  %-12s losses mean: won %.2f (n %d), lost %.2f (n %d), lost - won %+.2f" %
                  (nm, mean(lw), len(lw), mean(ll), len(ll), mean(ll) - mean(lw)))
    # the spike cell's own games: outcome and final margin
    S = [r for r in res if r["version"] == 5 and "spike<80" in r["w"]]
    print("\n== spike<80 cell games (v5): %d, won %d" % (len(S), sum(r["won"] for r in S)))
    for r in sorted(S, key=lambda r: r["final_margin"]):
        w = r["w"]["spike<80"]
        print("  %s %-22s %-8s won=%-5s %-18s margin %+6d last %4d | R %3d losses %2d ti_share %.3f d_conn %+d d_core %+d"
              % (r["gid"][:10], r["opponent"][:22], r["map"], r["won"], r["win_condition"], r["final_margin"], r["last"],
                 w["R"], w["losses"], w["ti_share"], w["d_conn"], w["d_core"]))


if __name__ == "__main__":
    main()
