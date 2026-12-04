"""Per-turn CPU summary of run_prof.py output dirs, and the top functions of the profiled worst turns.
  python3 -I experiments/2026-12-04-perf/summ.py OUT_DIR [--top N]"""
import glob
import os
import pstats
import sys

out = sys.argv[1]
top = int(sys.argv[sys.argv.index("--top") + 1]) if "--top" in sys.argv else 0
rows = {}
per_game = []
for d in sorted(glob.glob(os.path.join(out, "*_*"))):
    g = {}
    for f in glob.glob(os.path.join(d, "t_*.tsv")):
        for line in open(f):
            k, i, r, us = line.split()
            g.setdefault(k, []).append(int(us))
            rows.setdefault(k, []).append(int(us))
    per_game.append((os.path.basename(d), {k: (max(v), sorted(v)[int(len(v) * .99)], sum(1 for x in v if x > 10000))
                                            for k, v in g.items()}))


def q(v, p):
    v = sorted(v)
    return v[min(len(v) - 1, int(len(v) * p))]


print("kind turns mean_us p50 p99 p999 max over10ms over7ms")
for k, v in sorted(rows.items()):
    print(k, len(v), sum(v) // len(v), q(v, .5), q(v, .99), q(v, .999), max(v), sum(1 for x in v if x > 10000),
          sum(1 for x in v if x > 7000))
for n, g in per_game:
    print(n, " ".join("%s:max=%d,p99=%d,>10ms=%d" % (k, a, b, c) for k, (a, b, c) in sorted(g.items())))
if top:
    profs = glob.glob(os.path.join(out, "*", "p_*.prof"))
    if profs:
        st = pstats.Stats(profs[0])
        for p in profs[1:]:
            st.add(p)
        st.strip_dirs()
        st.sort_stats("cumulative").print_stats(top)
        st.sort_stats("tottime").print_stats(top)
