# Paired differences d = cand_w - base_w on the same (opp, map, seat, seed) in one Florent result file, for every pair of
# 'us' versions that share >= 40 such keys against live (non-puppet) opponents. Within-cell ICC of d across seeds,
# share of cells whose d is the same for every seed, and the design effect for m seeds per cell.
import json, sys, collections, os, itertools
def icc_oneway(groups):
    groups = [g for g in groups if len(g) >= 2]
    k = len(groups); N = sum(len(g) for g in groups)
    if k < 2: return None
    gm = sum(sum(g) for g in groups) / N
    ssb = sum(len(g) * (sum(g)/len(g) - gm) ** 2 for g in groups)
    ssw = sum(sum((x - sum(g)/len(g)) ** 2 for x in g) for g in groups)
    msb, msw = ssb / (k - 1), ssw / (N - k)
    n0 = (N - sum(len(g) ** 2 for g in groups) / N) / (k - 1)
    den = msb + (n0 - 1) * msw
    return (msb - msw) / den if den > 0 else None
root = sys.argv[1]
allcells = []
for dp, dn, fn in os.walk(root):
    if "/.claude/" in dp: continue
    for f in fn:
        if not f.endswith(".jsonl"): continue
        p = os.path.join(dp, f)
        res = collections.defaultdict(dict)
        try:
            for line in open(p, encoding="utf-8"):
                try: r = json.loads(line)
                except Exception: continue
                if not (isinstance(r, dict) and all(k in r for k in ("us", "opp", "map", "seat", "seed", "us_w")) and r["us_w"] in (True, False)):
                    continue
                if str(r["opp"]).startswith("pup"): continue
                res[str(r["us"])][(str(r["opp"]), str(r["map"]), str(r["seat"]), str(r["seed"]))] = int(r["us_w"])
        except Exception: continue
        for a, b in itertools.combinations(sorted(res), 2):
            keys = set(res[a]) & set(res[b])
            if len(keys) < 40: continue
            cells = collections.defaultdict(list)
            for k in keys:
                cells[k[:3]].append(res[a][k] - res[b][k])
            multi = [v for v in cells.values() if len(v) >= 2]
            if len(multi) < 5: continue
            allcells += multi
            same = sum(1 for v in multi if len(set(v)) == 1)
            nz = sum(1 for v in multi for x in v if x != 0)
            print("%-55s %-6s vs %-6s pairs=%4d cells=%3d nonzero d=%4.1f%% cells with one d for all seeds=%5.1f%% ICC(d)=%s" % (
                p.split("experiments/")[1][:55], a, b, sum(len(v) for v in multi), len(multi), 100.0 * nz / sum(len(v) for v in multi),
                100.0 * same / len(multi), None if icc_oneway(multi) is None else round(icc_oneway(multi), 3)))
m = [v for v in allcells]
icc = icc_oneway(m)
print("POOLED cells=%d pairs=%d ICC(d)=%.3f; seeds/cell mean=%.1f" % (len(m), sum(len(v) for v in m), icc, sum(len(v) for v in m) / len(m)))
for k in (2, 6, 12, 52, 104):
    print("  design effect for %3d seeds per cell: %.1f -> 3000 games act like %.0f" % (k, 1 + (k - 1) * icc, 3000 / (1 + (k - 1) * icc)))
