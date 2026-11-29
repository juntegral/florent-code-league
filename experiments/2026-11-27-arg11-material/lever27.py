"""Descriptive lever facts (not for decisions, docs/change-process.md "two layers"): connected titanium harvesters of our side at r100 and r150
(graphfeat flow_features connected_ti, state after turn r) per game, v27 (PKG2 server window) against the v20 holdn window of the same opponent, same map,
same seat (arg9 server games, experiments/2026-11-25-arg9-material). Games whose seat differs are listed but not paired. Held-out games and the
eight forbidden maps are refused before any decode (Holdout.why on both ids, graphfeat.refuse_holdout, map assert).
  python3 -I experiments/2026-11-27-arg11-material/lever27.py > lever27.md   (also lever27.json)"""
import json, os, sys, collections, statistics
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common27 as common  # noqa: E402
sys.path.insert(0, os.path.join(common.ROOT, "tools", "replay"))
import graphfeat as G  # noqa: E402
import common9 as c9  # noqa: E402

RS = (100, 150)


def feats(g):
    assert not g["holdout"] and g["map"] not in common.SEEN_FORBID
    G.refuse_holdout(g["path"], g["map"], g["team_id"])
    out = {}
    for st in G.iter_states(g["path"]):
        if st.r in RS:
            flow, conn = G.flow_features(st, g["seat"])
            out[st.r] = {"harvesters": flow["harvesters"], "connected": flow["connected"], "connected_ti": flow["connected_ti"]}
        if st.r >= max(RS):
            break
    return out


def main():
    print("$ python3 -I experiments/2026-11-27-arg11-material/lever27.py > lever27.md\n")
    gs27, _ = common.load27()
    gs20, _ = c9.load9()
    gs20 = [g for g in gs20 if g["arm"] == "holdn" and os.path.isfile(g["path"])]
    by20 = {(g["team"], g["map"]): g for g in gs20}
    rows, res = [], {}
    for g in sorted(gs27, key=lambda g: (g["team"], g["map"])):
        a = feats(g)
        b = by20.get((g["team"], g["map"]))
        bf = feats(b) if b else None
        same = bool(b and b["seat"] == g["seat"])
        res[g["gid"]] = {"team": g["team"], "map": g["map"], "seat26": g["seat"], "seat20": b["seat"] if b else None, "v27": a, "v20": bf, "same_seat": same}
        rows.append((g, b, a, bf, same))
    print("| opponent | map | seat v27 / v20 | v27 r100 harv / connected_ti | v20 r100 | v27 r150 harv / connected_ti | v20 r150 |")
    print("|---|---|---|---|---|---|---|")
    for g, b, a, bf, same in rows:
        def f(x, r):
            return "-" if x is None or r not in x else "%d / %d" % (x[r]["harvesters"], x[r]["connected_ti"])
        print("| %s | %s | %s / %s%s | %s | %s | %s | %s |" % (g["team"], g["map"], g["seat"], b["seat"] if b else "-", "" if same else " (differs)", f(a, 100), f(bf, 100), f(a, 150), f(bf, 150)))
    print("\n## per opponent, same-seat pairs only: sum of connected_ti (v27 vs v20), games\n")
    agg = collections.defaultdict(lambda: [0, 0, 0, 0, 0])
    for g, b, a, bf, same in rows:
        if not same or bf is None:
            continue
        x = agg[g["team"]]
        x[0] += 1
        for i, r in ((1, 100), (2, 150)):
            if r in a and r in bf:
                x[i] += a[r]["connected_ti"]; x[i + 2] += bf[r]["connected_ti"]
    print("| opponent | pairs | r100 v27 | r100 v20 | r150 v27 | r150 v20 |")
    print("|---|---|---|---|---|---|")
    for k, x in sorted(agg.items()):
        print("| %s | %d | %d | %d | %d | %d |" % (k, x[0], x[1], x[3], x[2], x[4]))
    tot = [sum(x[i] for x in agg.values()) for i in range(5)]
    print("| all same-seat pairs | %d | %d | %d | %d | %d |" % (tot[0], tot[1], tot[3], tot[2], tot[4]))
    print("\n## per opponent, ALL pairs regardless of seat (seat differs for Cookie SE and Erebus), both games present at the round; with / without oresund (economy map)\n")
    print("| opponent | pairs r150 | r150 v27 | r150 v20 | pairs r150 without oresund | r150 v27 | r150 v20 | pairs r100 | r100 v27 | r100 v20 |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    agg2 = collections.defaultdict(lambda: collections.Counter())
    for g, b, a, bf, same in rows:
        if bf is None:
            continue
        t = g["team"]
        if 150 in a and 150 in bf:
            agg2[t]["n150"] += 1; agg2[t]["a150"] += a[150]["connected_ti"]; agg2[t]["b150"] += bf[150]["connected_ti"]
            if g["map"] != "oresund":
                agg2[t]["n150x"] += 1; agg2[t]["a150x"] += a[150]["connected_ti"]; agg2[t]["b150x"] += bf[150]["connected_ti"]
        if 100 in a and 100 in bf:
            agg2[t]["n100"] += 1; agg2[t]["a100"] += a[100]["connected_ti"]; agg2[t]["b100"] += bf[100]["connected_ti"]
    tot2 = collections.Counter()
    for k, x in sorted(agg2.items()):
        tot2.update(x)
        print("| %s | %d | %d | %d | %d | %d | %d | %d | %d | %d |" % (k, x["n150"], x["a150"], x["b150"], x["n150x"], x["a150x"], x["b150x"], x["n100"], x["a100"], x["b100"]))
    x = tot2
    print("| all | %d | %d | %d | %d | %d | %d | %d | %d | %d |" % (x["n150"], x["a150"], x["b150"], x["n150x"], x["a150x"], x["b150x"], x["n100"], x["a100"], x["b100"]))
    allv = {r: [res[k]["v27"][r]["connected_ti"] for k in res if r in res[k]["v27"]] for r in RS}
    print("\nall 35 v27 games: mean connected_ti r100 %.2f, r150 %.2f (n=%d)" % (statistics.mean(allv[100]), statistics.mean(allv[150]), len(allv[100])))
    json.dump(res, open(os.path.join(HERE, "lever27.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
