"""M1' count, part G (docs/selection-argument-11.md 15): is the later strand (connected at birth, then cut while alive) knowable at ring time from
the harvester's place? Our titanium harvesters connected at birth/birth+1 (truth), non-oresund, v20 holdn (35 server games, no M1) and PKG2 (35 server
games): inside / outside the core's vision (squared distance from the harvester tile to the nearest tile of our core <= 36, doc:897), and chain length
proxy = the harvester's Manhattan distance to the core block. Outcomes while alive: ever cut (a round not connected), spike death with / without a
cut before the spike's placement. Facts only.
  FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-m1p-count/strand_dist.py > experiments/2026-11-27-m1p-count/strand_dist.md"""
import os, sys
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
from m1p_count import reach_series, conn, core_tiles  # noqa: E402


def main():
    print("$ FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-m1p-count/strand_dist.py > experiments/2026-11-27-m1p-count/strand_dist.md\n")
    gs27, _ = common.load27()
    gs20, _ = c9.load9()
    gs20 = [g for g in gs20 if g["arm"] == "holdn" and os.path.isfile(g["path"])]
    for name, gs in (("v20holdn", gs20), ("pkg2", gs27)):
        C = defaultdict(Counter)
        for g in gs:
            if g["map"] == "oresund":
                continue
            assert not g["holdout"] and g["map"] not in common.SEEN_FORBID
            GF.refuse_holdout(g["path"], g["map"], g["team_id"])
            G = L.Game(g, g["path"], None)
            T = G.T
            cblk = core_tiles(g["path"], G.us)
            rs = reach_series(g["path"], g["seat"])
            for (x, y), recs in T.blds.items():
                if T.env(x, y) != "ore_titanium":
                    continue
                for h in G.harvesters((x, y)):
                    if not (conn(rs, (x, y), h[0]) or conn(rs, (x, y), h[0] + 1)):
                        continue
                    d2 = min((x - a) ** 2 + (y - b) ** 2 for a, b in cblk)
                    md = min(abs(x - a) + abs(y - b) for a, b in cblk)
                    band = "vision" if d2 <= 36 else ("md<=10" if md <= 10 else "md>10")
                    end = h[1] if h[1] is not None else G.last
                    cut = next((q for q in range(h[0] + 2, end) if not conn(rs, (x, y), q)), None)
                    sd = G.spike_death(h, (x, y))
                    c = C[band]
                    c["n"] += 1
                    c["ever_cut"] += cut is not None
                    if sd is not None:
                        c["spike_death"] += 1
                        if cut is not None and cut < sd["r_place"]:
                            c["spike_after_cut"] += 1
                        else:
                            c["spike_while_conn"] += 1
        print("## %s (non-oresund; titanium harvesters connected at birth)\n" % name)
        print("| place | n | ever cut while alive | spike death | spike while connected | spike after a cut |")
        print("|---|---|---|---|---|---|")
        for b in ("vision", "md<=10", "md>10"):
            c = C[b]
            print("| %s | %d | %d | %d | %d | %d |" % (b, c["n"], c["ever_cut"], c["spike_death"], c["spike_while_conn"], c["spike_after_cut"]))
        print()


if __name__ == "__main__":
    main()
