"""v101 job lists for run101.py (seat B of hallands unless named).
  python3 -I jobs101.py final ARM > JOBS     paired seeds 1-6 (v75 and ARM) v RUSHT / CUTT / V75 mirror / SPIKER,
                                             seeds 1-3 v SENTRY and the tf67 / tf70 / clk69 puppets
  python3 -I jobs101.py fresh ARM > JOBS     seeds 7-12: ARM v RUSHT / CUTT / mirror / SPIKER, v75 v SPIKER
  python3 -I jobs101.py ident ARM > JOBS     seed 1, v75 and ARM on hallands A and other maps (games must be identical)
  python3 -I jobs101.py tle ARM > JOBS       seed 1, ARM v RUSHT / SPIKER (seat B) and hallands A v RUSHT (low-parallelism re-run)
Seeds already run in earlier batches may be listed again; summ101.py keeps the last row per (cell, arm, seed)."""
import sys

what, arm = sys.argv[1], sys.argv[2]
L = []
if what == "final":
    for s in range(1, 7):
        for o in ("rusht", "cutt", "v75", "spiker"):
            for a in ("v75", arm):
                L.append("vs hallands B %d %s %s" % (s, o, a))
    for s in range(1, 4):
        for a in ("v75", arm):
            L.append("vs hallands B %d sentry %s" % (s, a))
            for p in ("tf67", "tf70", "clk69"):
                L.append("pup %s_hallands_B %d %s" % (p, s, a))
elif what == "fresh":
    for s in range(7, 13):
        for o in ("rusht", "cutt", "v75", "spiker"):
            L.append("vs hallands B %d %s %s" % (s, o, arm))
        L.append("vs hallands B %d spiker v75" % s)
elif what == "ident":
    for m, st, o in (("hallands", "A", "rusht"), ("hallands", "A", "v75"), ("hallands", "A", "cutt"), ("heimaey", "A", "rusht"),
                     ("heimaey", "A", "v75"), ("fano", "A", "rusht"), ("samso", "B", "rusht"), ("sognefjord", "A", "rusht")):
        for a in ("v75", arm):
            L.append("vs %s %s 1 %s %s" % (m, st, o, a))
elif what == "tle":
    L += ["vs hallands B 1 rusht %s" % arm, "vs hallands B 1 spiker %s" % arm, "vs hallands A 1 rusht %s" % arm]
print("\n".join(L))
