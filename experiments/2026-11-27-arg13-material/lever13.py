"""Item 7 (lever narrative; descriptive, not for decisions) and R1 (7.6, spike bands) of argument 13: per game of the 70 PKG4 server games (v29) and the
56 fresh v20 server games (14.4, same pinned opponents; the fresh sample's seat / ticket mix differs): our connected Ti harvesters at r100 / r150
(graphfeat flow_features connected_ti, the lever-count definition), the first cut of each of our connected Ti harvesters (cutlib) with r <= 150 by cause and,
for spike cuts, the spike tile's Chebyshev band to our core (2, 3-4, >4), and every enemy spike born <= r150 that touches a live tile of ours at rp - 1 by
band (R1). Held-out games and the forbidden maps are refused before any decode.
  FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-arg13-material/lever13.py [--jobs 3] -> lever13.json, lever13_log.txt"""
import argparse, json, os, sys
from collections import Counter
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lib13 as L  # noqa: E402
common, G, cutlib, cheb = L.common, L.G, L.cutlib, L.cheb


def band(d):
    return "2" if d == 2 else "3-4" if d in (3, 4) else ">4"


def one(g):
    assert not g["holdout"] and g["map"] not in common.SEEN_FORBID
    G.refuse_holdout(g["path"], g["map"], g["team_id"])
    G.refuse_holdout(g["path"], g["map"], common.OUR_ID)
    S = g["seat"]
    out = {"gid": g["gid"], "set": g["arm"], "opp": common.short(g["team"]), "map": g["map"], "match": g["match_id"][:8], "ours": {}, "cuts": [], "spikes": []}
    for st in G.iter_states(g["path"]):
        if st.r in (100, 150):
            fo, _ = G.flow_features(st, S)
            out["ours"][st.r] = fo["connected_ti"]
        if st.r >= 150:
            break
    recs = cutlib.analyze(g["path"], S)
    ctx = cutlib.Ctx(g["path"])
    core = ctx.core[S]
    O = cutlib.other(S)
    cd = lambda p: min(cheb(p, q) for q in core)
    for rec in recs["harv"]:
        if rec["first_conn"] is None or not rec["cuts"]:
            continue
        cu = rec["cuts"][0]
        if cu["r"] > 150:
            continue
        e = {"r": cu["r"], "cause": cu.get("cause"), "h": [rec["x"], rec["y"]]}
        if cu.get("cause") == "spike" and cu.get("spike"):
            e["d"] = cu["spike"]["d_core"]
            e["band"] = band(cu["spike"]["d_core"])
            e["sid"] = cu["spike"]["id"]
        out["cuts"].append(e)
    # spikes touching a live tile (R1)
    live_by_r = {}
    for st in G.iter_states(g["path"]):
        if st.r > 150:
            break
        gS = G.flow_graph(st, S)
        reach = G._reach_core(gS)
        live_by_r[st.r] = L.P.live_paths(st, gS, reach, S, ctx)
    for l in ctx.spikes[O]:
        rp = l["born"]
        if rp > 150 or rp - 1 not in live_by_r:
            continue
        T = (l["x"], l["y"])
        if any(cheb(t, T) == 1 for t in live_by_r[rp - 1]):
            out["spikes"].append({"rp": rp, "tile": list(T), "d": cd(T), "band": band(cd(T))})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--holdn", action="store_true", help="only the v20 holdn window (argument 9 server games, 35) -> lever13_holdn.json (R1 base)")
    a = ap.parse_args()
    if a.holdn:
        gs, _ = common.c9.load9()
        gs = [g for g in gs if g["arm"] == "holdn" and os.path.isfile(g["path"]) and not g["holdout"]]
        print("$ FLORENT_SCRATCH=$F python3 -I experiments/2026-11-27-arg13-material/lever13.py --holdn --jobs %d (%d games)" % (a.jobs, len(gs)), flush=True)
        with Pool(a.jobs) as pool:
            rows = pool.map(one, gs)
        json.dump(rows, open(os.path.join(HERE, "lever13_holdn.json"), "w"), indent=1)
        return
    g29, _ = common.load13("v29")
    gf, _ = common.load13("fresh")
    print("$ FLORENT_SCRATCH=$F python3 -I experiments/2026-11-27-arg13-material/lever13.py --jobs %d (v29 %d games, fresh v20 %d games)" % (a.jobs, len(g29), len(gf)), flush=True)
    with Pool(a.jobs) as pool:
        rows = pool.map(one, g29 + gf)
    json.dump(rows, open(os.path.join(HERE, "lever13.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
