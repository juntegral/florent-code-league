# For Florent local result rows (us, opp, map, seat, seed, us_w): how much do outcomes vary across seeds within a cell
# (us, opp, map, seat)? And the one-way ANOVA ICC of us_w by cell and by map, per 'us'.
import json, sys, collections, statistics as st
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
for p in sys.argv[1:]:
    rows = [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]
    rows = [r for r in rows if all(k in r for k in ("us", "opp", "map", "seat", "seed", "us_w")) and r["us_w"] in (True, False)]
    print("==", p.split("experiments/")[1], "rows", len(rows))
    by_us = collections.defaultdict(list)
    for r in rows: by_us[r["us"]].append(r)
    for us, rr in sorted(by_us.items(), key=lambda kv: -len(kv[1]))[:3]:
        cells = collections.defaultdict(list)
        maps = collections.defaultdict(list)
        for r in rr:
            cells[(r["opp"], r["map"], r["seat"])].append(int(r["us_w"]))
            maps[r["map"]].append(int(r["us_w"]))
        multi = [v for v in cells.values() if len(v) >= 2]
        mixed = sum(1 for v in multi if 0 < sum(v) < len(v))
        print("  us=%s games=%d cells(>=2 seeds)=%d mixed-outcome cells=%d (%.0f%%) seeds/cell median=%s winrate=%.3f ICC_cell=%s ICC_map=%s" % (
            us, len(rr), len(multi), mixed, 100.0 * mixed / max(1, len(multi)), st.median([len(v) for v in multi]) if multi else None,
            sum(int(r["us_w"]) for r in rr) / len(rr),
            None if icc_oneway(list(cells.values())) is None else round(icc_oneway(list(cells.values())), 3),
            None if icc_oneway(list(maps.values())) is None else round(icc_oneway(list(maps.values())), 3)))
