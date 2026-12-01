"""Job list for rungames.py: sognefjord seeds 1-2, both seats, BOTS vs RUSHT / CUTT / V75 (and the V75 mirror), plus
other maps (seed 1, both seats) vs RUSHT for the identity check.
  python3 -I experiments/2026-12-01-v82-sognefjord/jobs.py BOT,BOT OTHERMAP,OTHERMAP CHECKBOT > JOBS"""
import sys
bots = sys.argv[1].split(",")
others = sys.argv[2].split(",") if len(sys.argv) > 2 and sys.argv[2] else []
check = sys.argv[3] if len(sys.argv) > 3 else None
out = set()
for b in bots:
    for s in (1, 2):
        for o in ("rusht", "cutt", "v75"):
            out.add(("sognefjord", s, b, o))
            out.add(("sognefjord", s, o, b))
for m in others:
    for b in ("v75", check):
        out.add((m, 1, b, "rusht"))
        out.add((m, 1, "rusht", b))
for j in sorted(out):
    print("%s %d %s %s" % j)
