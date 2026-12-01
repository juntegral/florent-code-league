import sys
# mkjobs.py ARM MAP SEAT SEEDS(a-b) [extra opp ...] -> jobs on stdout: base and ARM vs RUSHT/CUTT/mirror (seeds),
# SPIKER/SENTRY (first seed), and the extra opponents (e.g. pup:x) over the seeds
arm, m, seat, sd = sys.argv[1:5]
a, b = map(int, sd.split("-"))
extra = sys.argv[5:]
for s in range(a, b + 1):
    for o in ["rusht", "cutt", "mirror"] + extra:
        for u in ("base", arm):
            print(u, o, m, seat, s)
for o in ("spiker", "sentry"):
    for u in ("base", arm):
        print(u, o, m, seat, a)
