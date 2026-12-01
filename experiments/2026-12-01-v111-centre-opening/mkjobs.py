"""Job lists for run111.py.  python3 -I mkjobs.py NAME > jobs_NAME.txt"""
import sys

name = sys.argv[1]
J = []
if name == "screen":
    for seed in (1, 2, 3):
        for opp in ("rusht", "cutt", "mirror"):
            for us in ("v75", "HA40x", "HA60x"):
                J.append("%s %s hallands A %d" % (us, opp, seed))
            for us in ("v75", "HB40x", "HB60x"):
                J.append("%s %s hallands B %d" % (us, opp, seed))
    for seed in (1, 2):
        J.append("v75 pup:clk68_hallands_A hallands A %d" % seed)
        J.append("v75 pup:clk69_hallands_B hallands B %d" % seed)
elif name == "screen2":
    # the screen cut down under load 15 (HA60 / HA60x lost RUSHT A s1 twice: dropped; one seat-B arm)
    for seed in (1, 2, 3):
        for opp in ("rusht", "cutt", "mirror"):
            for us in ("v75", "HA40x"):
                J.append("%s %s hallands A %d" % (us, opp, seed))
            for us in ("v75", "HB60x"):
                J.append("%s %s hallands B %d" % (us, opp, seed))
    for seed in (1, 2):
        for us in ("v75", "HA40x"):
            J.append("%s pup:clk68_hallands_A hallands A %d" % (us, seed))
        for us in ("v75", "HB60x"):
            J.append("%s pup:clk69_hallands_B hallands B %d" % (us, seed))
elif name.startswith("full:"):
    # full:ARM_A,ARM_B:SEEDS  e.g. full:HA40x,HB60x:1-6
    _, arms, seeds = name.split(":")
    a, b = arms.split(",")
    s0, s1 = map(int, seeds.split("-"))
    for seed in range(s0, s1 + 1):
        for opp in ("rusht", "cutt", "mirror", "spiker", "sentry", "pup:clk68_hallands_A"):
            for us in ("v75", a):
                J.append("%s %s hallands A %d" % (us, opp, seed))
        for opp in ("rusht", "cutt", "mirror", "spiker", "sentry", "pup:clk69_hallands_B"):
            for us in ("v75", b):
                J.append("%s %s hallands B %d" % (us, opp, seed))
print("\n".join(J))
