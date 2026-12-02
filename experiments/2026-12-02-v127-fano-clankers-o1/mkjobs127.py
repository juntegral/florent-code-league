#!/usr/bin/env python3
"""v127 job lists (run126.py format: US OPP MAP SEAT SEED).
  python3 -I mkjobs127.py BASE ARM SEAT SEEDS OUT [--targets-only]
SEEDS like 1-6. Seat B opponents: Clankers / O(1) / Fable / TF fano-B puppets, RUSHT, CUTT, mirror, SPIKER, SENTRY;
seat A: Clankers / Fable / TF / O(1) fano-A puppets and the same five. --targets-only keeps the Clankers / O(1)
puppets plus the Fable ones (the v126 cell) and RUSHT / CUTT / mirror."""
import sys

base, arm, seat, seeds, out = sys.argv[1:6]
a, b = (int(x) for x in seeds.split("-"))
OPP = {"B": ["pup:clk92b_fano_B", "pup:o192b_fano_B", "pup:o192c_fano_B", "pup:fab92b_fano_B", "pup:fab90b_fano_B",
             "pup:fabm92b_fano_B", "pup:fabm90b_fano_B", "pup:tf92b_fano_B", "pup:tf90b_fano_B",
             "rusht", "cutt", "mirror", "spiker", "sentry"],
       "A": ["pup:clk90a_fano_A", "pup:fab92a_fano_A", "pup:tf90a_fano_A", "pup:o188a_fano_A",
             "rusht", "cutt", "mirror", "spiker", "sentry"]}
TGT = {"B": ["pup:clk92b_fano_B", "pup:o192b_fano_B", "pup:o192c_fano_B", "pup:fab92b_fano_B", "pup:fabm90b_fano_B",
             "rusht", "cutt", "mirror"],
       "A": ["pup:clk90a_fano_A", "pup:fab92a_fano_A", "pup:tf90a_fano_A", "rusht", "cutt", "mirror"]}
opps = TGT[seat] if "--targets-only" in sys.argv else OPP[seat]
lines = ["%s %s fano %s %d" % (u, o, seat, s) for s in range(a, b + 1) for o in opps for u in (base, arm)]
open(out, "w").write("\n".join(lines) + "\n")
print(len(lines))
