"""M1' count, part F (docs/selection-argument-11.md 15): of our titanium harvesters killed by an enemy spike (lib27 spike_death, the deciding spike =
the first enemy spike that fired at the tile), how many were connected to the core (truth, graphfeat, state after turn r) just before the deciding
spike stood (r_place - 1), and since when they had been cut. Windows: the 35 v20 holdn server games (no M1) and the 35 PKG2 server games (M1 on).
Non-oresund games; per opponent. Also the harvester's age at r_place. Facts only.
  FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-m1p-count/stranded.py > experiments/2026-11-27-m1p-count/stranded.md  (also stranded.json)"""
import json, os, sys, statistics
from collections import Counter, defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
MAT = os.path.join(HERE, "..", "2026-11-27-arg11-material")
sys.path.insert(0, MAT)
sys.path.insert(0, HERE)
import common27 as common  # noqa: E402
sys.path.insert(0, os.path.join(common.ROOT, "tools", "replay"))
import graphfeat as GF  # noqa: E402
import common9 as c9  # noqa: E402
import lib27 as L  # noqa: E402
from m1p_count import reach_series, conn  # noqa: E402

TEAMS = ["EMPEROR Tung", "Pantheon", "Torsko", "Cookie SE", "Erebus"]


def one(g):
    assert not g["holdout"] and g["map"] not in common.SEEN_FORBID
    GF.refuse_holdout(g["path"], g["map"], g["team_id"])
    G = L.Game(g, g["path"], None)
    rs = reach_series(g["path"], g["seat"])
    out = []
    for (x, y), recs in G.T.blds.items():
        if G.T.env(x, y) != "ore_titanium":
            continue
        for h in G.harvesters((x, y)):
            sd = G.spike_death(h, (x, y))
            if sd is None:
                continue
            rp = sd["r_place"]
            c = conn(rs, (x, y), rp - 1)
            last = None
            for q in range(h[0], rp):
                if conn(rs, (x, y), q):
                    last = q
            out.append({"tile": (x, y), "born": h[0], "r_place": rp, "r_death": sd["r_death"], "conn_before": c, "last_conn": last,
                        "ever": last is not None, "age": rp - h[0], "le150": rp <= 150})
    return out


def main():
    print("$ FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-m1p-count/stranded.py > experiments/2026-11-27-m1p-count/stranded.md\n")
    gs27, _ = common.load27()
    gs20, _ = c9.load9()
    gs20 = [g for g in gs20 if g["arm"] == "holdn" and os.path.isfile(g["path"])]
    res = {}
    for name, gs in (("v20holdn", gs20), ("pkg2", gs27)):
        C = defaultdict(Counter)
        gaps = []
        rows = []
        for g in gs:
            if g["map"] == "oresund":
                continue
            for d in one(g):
                d.update(team=g["team"], map=g["map"], gid=g["gid"])
                rows.append(d)
                c = C[g["team"]]
                c["spike_killed"] += 1
                c["conn_before"] += d["conn_before"]
                c["never_conn"] += not d["ever"]
                c["cut_before"] += d["ever"] and not d["conn_before"]
                if d["le150"]:
                    c["le150_spike_killed"] += 1
                    c["le150_conn_before"] += d["conn_before"]
                if d["ever"] and not d["conn_before"]:
                    gaps.append(d["r_place"] - 1 - d["last_conn"])
        res[name] = {"by": {t: dict(C[t]) for t in TEAMS}, "gaps": gaps, "rows": rows}
        print("## %s (non-oresund)\n" % name)
        print("| quantity | " + " | ".join(TEAMS) + " | all |")
        print("|---|" + "---|" * 6)
        for k in ("spike_killed", "conn_before", "cut_before", "never_conn", "le150_spike_killed", "le150_conn_before"):
            print("| %s | %s | %d |" % (k, " | ".join(str(C[t][k]) for t in TEAMS), sum(C[t][k] for t in TEAMS)))
        if gaps:
            q = statistics.quantiles(gaps, n=4) if len(gaps) > 1 else gaps
            print("\nrounds from the last connected round to the spike's placement (cut before): n=%d median %s quartiles %s\n" % (
                len(gaps), statistics.median(gaps), q))
    json.dump(res, open(os.path.join(HERE, "stranded.json"), "w"), indent=0, default=list)


if __name__ == "__main__":
    main()
