"""Per test bot: wins / games vs each opponent and seat from rungames.py lines (A, B folder names), plus safety sums.
  python3 -I experiments/2026-11-30-v78-cells/agg.py RES.jsonl BOT [BOT ...]"""
import json, sys
from collections import defaultdict
rows = [json.loads(l) for l in open(sys.argv[1]) if l.strip()]
for bot in sys.argv[2:]:
    t = defaultdict(list)
    bad = 0
    for r in rows:
        for seat, other in (("A", "B"), ("B", "A")):
            if r[seat] != bot:
                continue
            if r[other] == bot:
                continue
            win = r["winner"] == seat
            ti = r["ti" + seat], r["ti" + other]
            t[(r["map"], r[other], seat)].append("%s%s %s/%s%s" % ("W" if win else "L", r["seed"], ti[0], ti[1],
                                                                   "" if r["turns"] == 1000 else " r%s" % r["turns"]))
            bad += r["tracebacks"] + sum(v for k, v in r["tled"].items() if k in "AB") + \
                sum(r["errors"].values()) + sum(r["over10"].values())
    mirror = [r for r in rows if r["A"] == bot and r["B"] == bot]
    w = sum(1 for k, v in t.items() for x in v if x[0] == "W")
    n = sum(len(v) for v in t.values())
    print("%s: %d/%d  safety(tb+tle+err+over10)=%d" % (bot, w, n, bad))
    for k in sorted(t):
        print("   %s vs %s seat %s: %s" % (k[0], k[1], k[2], "  ".join(t[k])))
