"""Jobs lines for rungames.py: map seed A B.  python3 -I mkjobs.py SEEDS ARMS_B ARMS_A > jobs
ARMS_B: comma list of arms tested in seat B (opponents cutt, rusht, v75 in seat A); ARMS_A likewise for seat A."""
import sys
seeds = sys.argv[1].split(",")
armsB = [a for a in sys.argv[2].split(",") if a]
armsA = [a for a in sys.argv[3].split(",") if a] if len(sys.argv) > 3 else []
for s in seeds:
    for a in armsB:
        for o in ("rusht", "cutt", "v75"):
            print("fano", s, o, a)
    for a in armsA:
        for o in ("rusht", "cutt", "v75"):
            print("fano", s, a, o)
