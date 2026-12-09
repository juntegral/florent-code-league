# Pooled over all Florent local result files: within-cell (file, us, opp, map, seat) outcome variation across seeds,
# separately for puppet opponents (non-reactive replays) and live bot opponents (rusht, cutt, mirror, spiker, sentry...).
import json, sys, collections, os

def icc_oneway(groups):
    # ANOVA estimator of ICC for binary outcomes; groups: list of lists
    groups = [g for g in groups if len(g) >= 2]
    k = len(groups); N = sum(len(g) for g in groups)
    if k < 2: return None
    gm = sum(sum(g) for g in groups) / N
    ssb = sum(len(g) * (sum(g)/len(g) - gm) ** 2 for g in groups)
    ssw = sum(sum((x - sum(g)/len(g)) ** 2 for x in g) for g in groups)
    msb, msw = ssb / (k - 1), ssw / (N - k)
    n0 = (N - sum(len(g) ** 2 for g in groups) / N) / (k - 1)
    return (msb - msw) / (msb + (n0 - 1) * msw) if (msb + (n0 - 1) * msw) > 0 else None
root = sys.argv[1]
cells = {"pup": collections.defaultdict(list), "live": collections.defaultdict(list)}
for dp, dn, fn in os.walk(root):
    if "/.claude/" in dp: continue
    for f in fn:
        if not f.endswith(".jsonl"): continue
        p = os.path.join(dp, f)
        seen = set()
        try:
            for line in open(p, encoding="utf-8"):
                try: r = json.loads(line)
                except Exception: continue
                if not (isinstance(r, dict) and all(k in r for k in ("us", "opp", "map", "seat", "seed", "us_w")) and r["us_w"] in (True, False)):
                    continue
                key = (p, str(r["us"]), str(r["opp"]), str(r["map"]), str(r["seat"]))
                sk = key + (str(r["seed"]),)
                if sk in seen: continue          # count each (cell, seed) once
                seen.add(sk)
                kind = "pup" if str(r["opp"]).startswith("pup") else "live"
                cells[kind][key].append(int(r["us_w"]))
        except Exception: pass
for kind, cs in cells.items():
    multi = [v for v in cs.values() if len(v) >= 2]
    mixed = sum(1 for v in multi if 0 < sum(v) < len(v))
    games = sum(len(v) for v in multi)
    # expected share of mixed cells if every game were an independent coin with the cell-pooled win rate
    exp_mixed = 0.0
    tot = sum(sum(v) for v in multi) / games
    for v in multi:
        n = len(v); p = tot
        exp_mixed += 1 - p ** n - (1 - p) ** n
    print("%s: cells with >=2 seeds=%d, games=%d, mixed-outcome cells=%d (%.1f%%), expected if games independent at the pooled rate %.3f: %.1f%%, ICC(cell)=%.3f" % (
        kind, len(multi), games, mixed, 100.0 * mixed / len(multi), tot, 100.0 * exp_mixed / len(multi), icc_oneway(multi)))
