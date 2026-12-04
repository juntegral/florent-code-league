"""Pair two run_set.py logs by game name: W-L of each on the games both finished, games that flipped, TLE/ERR sums.
  python3 -I experiments/2026-12-04-perf/pair.py NEW_LOG HEAD_LOG"""
import sys


def read(p):
    out = {}
    for line in open(p):
        f = line.split()
        if len(f) >= 3 and f[1] in ("W", "L"):
            out[f[0]] = f
    return out


a, b = read(sys.argv[1]), read(sys.argv[2])
both = sorted(set(a) & set(b))
wa = sum(1 for n in both if a[n][1] == "W")
wb = sum(1 for n in both if b[n][1] == "W")
print("paired games %d  new %d-%d  head %d-%d" % (len(both), wa, len(both) - wa, wb, len(both) - wb))
for n in both:
    if a[n][1] != b[n][1]:
        print("flip %s new %s %s r%s  head %s %s r%s" % (n, a[n][1], a[n][2], a[n][3], b[n][1], b[n][2], b[n][3]))


def sums(d):
    tb = sum(int(f[-2].split("=")[1]) for f in d.values() if f[-2].startswith("tb="))
    tle = sum(int(f[-1].split("=")[1]) for f in d.values() if f[-1].startswith("tle="))
    return tb, tle


print("new all %d games tb=%d tle=%d | head all %d games tb=%d tle=%d" % ((len(a),) + sums(a) + (len(b),) + sums(b)))
