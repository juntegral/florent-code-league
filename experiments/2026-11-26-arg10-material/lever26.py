"""Descriptive lever facts (not for decisions, docs/change-process.md "two layers"): connected titanium harvesters of our side at r100 and r150
(graphfeat flow_features connected_ti, state after turn r) per game, v26 (PKG1 server window) against the v20 holdn window of the same opponent, same map,
same seat (arg9 server games, experiments/2026-11-25-arg9-material). Games whose seat differs are listed but not paired. Held-out games and the
eight forbidden maps are refused before any decode (Holdout.why on both ids, graphfeat.refuse_holdout, map assert).
  python3 -I experiments/2026-11-26-arg10-material/lever26.py > lever26.md   (also lever26.json)"""
import json, os, sys, collections, statistics
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common26 as common  # noqa: E402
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
    print("$ python3 -I experiments/2026-11-26-arg10-material/lever26.py > lever26.md\n")
    gs26, _ = common.load26()
    gs20, _ = c9.load9()
    gs20 = [g for g in gs20 if g["arm"] == "holdn" and os.path.isfile(g["path"])]
    by20 = {(g["team"], g["map"]): g for g in gs20}
    rows, res = [], {}
    for g in sorted(gs26, key=lambda g: (g["team"], g["map"])):
        a = feats(g)
        b = by20.get((g["team"], g["map"]))
        bf = feats(b) if b else None
        same = bool(b and b["seat"] == g["seat"])
        res[g["gid"]] = {"team": g["team"], "map": g["map"], "seat26": g["seat"], "seat20": b["seat"] if b else None, "v26": a, "v20": bf, "same_seat": same}
        rows.append((g, b, a, bf, same))
    print("| opponent | map | seat v26 / v20 | v26 r100 harv / connected_ti | v20 r100 | v26 r150 harv / connected_ti | v20 r150 |")
    print("|---|---|---|---|---|---|---|")
    for g, b, a, bf, same in rows:
        def f(x, r):
            return "-" if x is None or r not in x else "%d / %d" % (x[r]["harvesters"], x[r]["connected_ti"])
        print("| %s | %s | %s / %s%s | %s | %s | %s | %s |" % (g["team"], g["map"], g["seat"], b["seat"] if b else "-", "" if same else " (differs)", f(a, 100), f(bf, 100), f(a, 150), f(bf, 150)))
    print("\n## per opponent, same-seat pairs only: sum of connected_ti (v26 vs v20), games\n")
    agg = collections.defaultdict(lambda: [0, 0, 0, 0, 0])
    for g, b, a, bf, same in rows:
        if not same or bf is None:
            continue
        x = agg[g["team"]]
        x[0] += 1
        for i, r in ((1, 100), (2, 150)):
            if r in a and r in bf:
                x[i] += a[r]["connected_ti"]; x[i + 2] += bf[r]["connected_ti"]
    print("| opponent | pairs | r100 v26 | r100 v20 | r150 v26 | r150 v20 |")
    print("|---|---|---|---|---|---|")
    for k, x in sorted(agg.items()):
        print("| %s | %d | %d | %d | %d | %d |" % (k, x[0], x[1], x[3], x[2], x[4]))
    tot = [sum(x[i] for x in agg.values()) for i in range(5)]
    print("| all same-seat pairs | %d | %d | %d | %d | %d |" % (tot[0], tot[1], tot[3], tot[2], tot[4]))
    allv = {r: [res[k]["v26"][r]["connected_ti"] for k in res if r in res[k]["v26"]] for r in RS}
    print("\nall 35 v26 games: mean connected_ti r100 %.2f, r150 %.2f (n=%d)" % (statistics.mean(allv[100]), statistics.mean(allv[150]), len(allv[100])))
    json.dump(res, open(os.path.join(HERE, "lever26.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
