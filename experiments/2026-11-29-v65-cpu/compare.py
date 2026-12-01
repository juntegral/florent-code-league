"""Before / after over the same job list (the before run's replays in SCR0, the after run's in SCR1, the same file names
with OURS0 -> OURS1 in them).
1. Per map: max unit turn of our side (us) before / after, turns >= 6 ms, tled turns, and the "work" max: per (unit,
   round) the smaller of the two runs' times, its max over the map's games (a turn slow in one run only is the machine;
   the two runs are the same game when the bot plays the same, item 2).
2. Same game: every decoded round (decode.py rounds: Ti, HP, units per side) equal, per game; a differing game lists its
   first differing round and whether either run had a tled turn or a walk_cut (stderr V3 stats) by then.
  python3 -I compare.py SCR0 SCR1 OURS0 OURS1 JOBFILE0"""
import json, os, sys
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run

s0, s1, o0, o1, jf = sys.argv[1:6]
jobs = [l.split() for l in open(jf) if l.strip() and not l.startswith("#")]
per = defaultdict(lambda: {"max0": 0, "max1": 0, "n6_0": 0, "n6_1": 0, "tle0": 0, "tle1": 0, "work": 0, "where": None})
same = diff = 0
for m, seed, a, b in jobs:
    tag0 = "%s_s%s_%s_%s" % (m, seed, a, b)
    tag1 = tag0.replace(o0, o1)
    sides = [t for t, x in (("A", a), ("B", b)) if x == o0]
    try:
        d0, al0 = run.times(os.path.join(s0, tag0 + ".replay26"))
        d1, al1 = run.times(os.path.join(s1, tag1 + ".replay26"))
    except Exception as e:
        print("missing", tag0, str(e)[:80])
        continue
    t0 = {(x[3], x[0]): x for x in al0 if x[1] in sides}
    t1 = {(x[3], x[0]): x for x in al1 if x[1] in sides}
    p = per[m]
    for k, x in t0.items():
        p["max0"] = max(p["max0"], x[4])
        p["n6_0"] += x[4] >= 6000
        p["tle0"] += x[5]
    for k, x in t1.items():
        p["max1"] = max(p["max1"], x[4])
        p["n6_1"] += x[4] >= 6000
        p["tle1"] += x[5]
        if k in t0:
            w = min(x[4], t0[k][4])
            if w > p["work"]:
                p["work"] = w
                p["where"] = (seed, a + "-" + b, x[0], x[2], t0[k][4], x[4])
    r0, r1 = d0["rounds"], d1["rounds"]
    first = next((i for i in range(min(len(r0), len(r1))) if r0[i] != r1[i]), None)
    if first is None and len(r0) == len(r1):
        same += 1
    else:
        diff += 1
        fr = first if first is not None else min(len(r0), len(r1))
        tl = [x[0] for x in al0 + al1 if x[5] and x[0] <= fr]
        print("DIFF %s first round %s (rounds %d / %d) tled<=first: %s" % (tag0, fr, len(r0), len(r1), sorted(set(tl))[:5]))
print("same games %d, different %d" % (same, diff))
print("%-11s %8s %8s %5s %5s %5s %5s %8s  %s" % ("map", "max0", "max1", "n6_0", "n6_1", "tle0", "tle1", "work", "work at (seed, game, round, kind, us0, us1)"))
for m in sorted(per):
    p = per[m]
    print("%-11s %8d %8d %5d %5d %5d %5d %8d  %s" % (m, p["max0"], p["max1"], p["n6_0"], p["n6_1"], p["tle0"], p["tle1"],
                                                    p["work"], p["where"]))
