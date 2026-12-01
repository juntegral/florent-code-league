"""Second batch job list (jobs95b.txt): RUSHT / CUTT / V75 mirror on samso, fano, heimaey (seed 1, both seats), the
remaining sognefjord RUSHT / CUTT seats (seed 1) and the sognefjord mirror on fresh seeds 7-12.
  python3 -I experiments/2026-12-01-v95-clankers-mines/mkjobs95b.py > experiments/2026-12-01-v95-clankers-mines/jobs95b.txt"""
PAIRS = ["m95 v75", "v75 m95", "v75 v75", "m95 rusht", "v75 rusht", "rusht m95", "rusht v75",
         "cutt m95", "cutt v75", "m95 cutt", "v75 cutt"]
for m in ("samso", "fano", "heimaey"):
    for j in PAIRS:
        print(m, 1, j)
for j in ("rusht m95", "rusht v75", "m95 cutt", "v75 cutt"):
    print("sognefjord", 1, j)
for s in range(7, 13):
    for j in ("m95 v75", "v75 v75", "v75 m95"):
        print("sognefjord", s, j)
