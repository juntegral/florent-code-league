"""Item 8 (lever narrative, descriptive, not for decisions): connected titanium harvesters at r150 (graphfeat flow_features connected_ti, state after turn r, the
lever-count definition of experiments/2026-11-26-lever-count/README.md) of the OPPONENT side and of OUR side in the 70 v28 server games, against the same pinned five in the v20 holdn
window (arg9 server games, 35, same maps; same seat or not listed). Held-out games and the forbidden maps are refused before any decode.
  FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-arg12-material/lever28.py > experiments/2026-11-27-arg12-material/lever28_log.txt  (lever28.json)"""
import collections, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lib28 as L  # noqa: E402
import graphfeat as G  # noqa: E402
import common9 as c9  # noqa: E402

RS = (100, 150)


def feats(g, last):
    assert not g["holdout"] and g["map"] not in L.common.SEEN_FORBID
    G.refuse_holdout(g["path"], g["map"], g["team_id"])
    G.refuse_holdout(g["path"], g["map"], L.common.OUR_ID)
    opp = "B" if g["seat"] == "A" else "A"
    out = {}
    for st in G.iter_states(g["path"]):
        if st.r in RS:
            fo, _ = G.flow_features(st, g["seat"])
            fe, _ = G.flow_features(st, opp)
            out[st.r] = {"ours": fo["connected_ti"], "opp": fe["connected_ti"], "ours_h": fo["harvesters"], "opp_h": fe["harvesters"]}
        if st.r >= max(RS):
            break
    return out


def one(g):
    return g["gid"], feats(g, 150)


def main():
    from multiprocessing import Pool
    g28, _ = L.common.load28()
    g20, _ = c9.load9()
    g20 = [g for g in g20 if g["arm"] == "holdn" and os.path.isfile(g["path"])]
    print("$ FLORENT_SCRATCH=$F python3 -I experiments/2026-11-27-arg12-material/lever28.py (v28 %d games, v20 holdn %d games)" % (len(g28), len(g20)), flush=True)
    with Pool(3) as p:
        r28 = dict(p.map(one, g28))
        r20 = dict(p.map(one, g20))
    json.dump({"v28": r28, "v20": r20}, open(os.path.join(HERE, "lever28.json"), "w"), indent=1)
    rows = []
    for name, gs, rr in (("v28", g28, r28), ("v20 holdn", g20, r20)):
        for ox in (False, True):
            for t in ["all"] + list(L.common.TEN):
                sel = [g for g in gs if (t == "all" or g["team"] == t) and (not ox or g["map"] != "oresund") and 150 in rr[g["gid"]]]
                if not sel:
                    continue
                n = len(sel)
                so = sum(rr[g["gid"]][150]["opp"] for g in sel)
                su = sum(rr[g["gid"]][150]["ours"] for g in sel)
                rows.append((name, "without oresund" if ox else "all maps", t, n, so, "%.2f" % (so / n), su, "%.2f" % (su / n)))
    print(L.table(("window", "maps", "opponent", "games with r150", "opp sum connected_ti r150", "opp mean", "ours sum", "ours mean"), rows))
    # groups
    for name, gs, rr in (("v28", g28, r28), ("v20 holdn", g20, r20)):
        for grp, teams in (("pinned five", L.common.PINNED), ("other five", L.common.OTHERS)):
            sel = [g for g in gs if g["team"] in teams and g["map"] != "oresund" and 150 in rr[g["gid"]]]
            if sel:
                print("%s %s without oresund: games %d, opponent mean r150 connected_ti %.2f, ours %.2f" % (
                    name, grp, len(sel), sum(rr[g["gid"]][150]["opp"] for g in sel) / float(len(sel)), sum(rr[g["gid"]][150]["ours"] for g in sel) / float(len(sel))))
    # same-seat same-map pairs v28 vs v20 for the pinned five
    by20 = {(g["team"], g["map"]): g for g in g20}
    pr = collections.defaultdict(lambda: [0, 0, 0, 0, 0])
    for g in g28:
        b = by20.get((g["team"], g["map"]))
        if not b or g["map"] == "oresund" or 150 not in r28[g["gid"]] or 150 not in r20[b["gid"]]:
            continue
        x = pr[g["team"]]
        x[0] += 1
        x[1] += r28[g["gid"]][150]["opp"]; x[2] += r20[b["gid"]][150]["opp"]
        x[3] += r28[g["gid"]][150]["ours"]; x[4] += r20[b["gid"]][150]["ours"]
    print("\npairs (same opponent and map, without oresund; seat may differ: Cookie SE and Erebus sit on the other side in v20):")
    print(L.table(("opponent", "pairs", "opp v28", "opp v20", "ours v28", "ours v20"), [(t, *x) for t, x in sorted(pr.items())]))


if __name__ == "__main__":
    main()
