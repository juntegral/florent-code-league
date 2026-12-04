"""Two run_set result files side by side: W-L, flips, our Ti collected (sum, per-game differences).
  python3 -I experiments/2026-12-04-selfblock/compare.py BASE/results.txt NEW/results.txt"""
import sys


def load(p):
    out = {}
    for ln in open(p):
        f = ln.split()
        if len(f) >= 6 and f[1] in ("W", "L"):
            out[f[0]] = (f[1], int(f[4]), int(f[5]), int(f[3]))
    return out


a, b = load(sys.argv[1]), load(sys.argv[2])
common = sorted(set(a) & set(b))
print("games", len(common))
print("W-L base %d-%d new %d-%d" % (sum(a[g][0] == "W" for g in common), sum(a[g][0] == "L" for g in common),
                                    sum(b[g][0] == "W" for g in common), sum(b[g][0] == "L" for g in common)))
same = [g for g in common if a[g] == b[g]]
print("identical games (result, turns, both Ti collected):", len(same))
for g in common:
    if a[g] != b[g]:
        print("diff %-28s %s -> %s  ours %6d -> %6d  theirs %6d -> %6d  turns %d -> %d" % (
            g, a[g][0], b[g][0], a[g][1], b[g][1], a[g][2], b[g][2], a[g][3], b[g][3]))
d = [b[g][1] - a[g][1] for g in common]
print("our ti collected sum base %d new %d; new higher in %d, lower in %d of %d" % (
    sum(a[g][1] for g in common), sum(b[g][1] for g in common), sum(x > 0 for x in d), sum(x < 0 for x in d), len(d)))
