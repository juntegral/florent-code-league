"""Cross-team resource moves (stacks our harvesters / conveyors handed to Big O buildings and the reverse), from
decode.py's flow_in_cross_total (a distribute_resources move whose source tile is one team's building and whose target
tile is the other team's; R-HAR-04: a harvester gives its stacks in turn to every accepting neighbour, enemy conveyors
included, and the stolen stacks count toward the enemy's titanium collected). One stack = 10 (docs/florent-docs.md:1824,
STACK_SIZE). Per game, at r50, r100, r200, r400 and the end: titanium_collected of both, stacks into Big O from us
(Bin) and into us from Big O (Ain). Reads the decoded games in DECODED (verify_maps.py output).
Usage: python3 -I leak.py DECODED_DIR"""
import json
import os
import sys
d = sys.argv[1]
print("game  r     tiA   tiB   B_in_from_A  A_in_from_B")
for n in (1, 2, 4, 5, 6, 7):
    g = json.load(open(os.path.join(d, "game_%d.json" % n)))
    R = g["rounds"]
    for r in (50, 100, 200, 400, len(R) - 1):
        a, b = R[r]["A"], R[r]["B"]
        print("%4d %4d %6d %6d %8d %10d" % (n, r, a["titanium_collected"], b["titanium_collected"],
                                            b["flow_in_cross_total"], a["flow_in_cross_total"]))
