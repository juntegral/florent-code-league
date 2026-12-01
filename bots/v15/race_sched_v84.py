"""v84 joseki tree for tjorn seat A (docs/build-v84-joseki-tree-2026-12-01.md; race_tree.py): the v80 order (Clankers'
seat-A opening to r70) with branches. No branch fires: the v80 order as before. A branch fires (an enemy spike beside a
tile of the order): the builder that sees it (the nearest friendly builder to the spike) plays a duel (a spike of mine
beside it, healed from a stand out of reach) and then goes back to its order.
Evidence (server v55-v61 tjorn, decoded): the spikes that cut our seat-A order stood beside the centre line
(Coreflood (6,15) r14 (7,15) r16, Merch (7,15) r20 (6,13) r24 (7,14) r42), on the two lanes from the top corner into
the core (Coreflood (4,11) r30 (0,11) r33 (1,8) r56, Merch (4,11) r29) and in the top corner (Clankers (4,1) r61
(1,1) r63); the reply (a spike beside the enemy one, r6-20 after it) is what Coreflood 7cbefafc g1 and Clankers
520111ec g7 (seat B) did to the spikes of this same order beside their centre ore."""
from race_sched_v80 import SCHEDS_V80

CENTRE = [(5, 14), (6, 14), (7, 14), (8, 14), (8, 15), (8, 16)]
LANES = ([(0, y) for y in range(2, 11)] + [(1, 10), (1, 11), (2, 11), (3, 11), (3, 12)]
         + [(4, y) for y in range(7, 13)])
CORNER = [(0, 0), (0, 1), (5, 0), (5, 1), (6, 0), (6, 1), (1, 0), (1, 1), (1, 2), (2, 2), (3, 2), (4, 0), (4, 1),
          (4, 2)]
SRC = "7cbefafc g1 B (Coreflood) spikes (12,15) r22 (13,16) r36 beside ours; 520111ec g7 B (Clankers) (13,16) r23"

TREE_TJORN_A = [
    {"name": "mid-spike", "spike": True, "near": CENTRE, "d": 1, "by": 50, "do": "duel", "src": SRC},
    {"name": "lane-spike", "spike": True, "near": LANES, "d": 1, "by": 70, "do": "duel", "src": SRC},
    {"name": "corner-spike", "spike": True, "near": CORNER, "d": 1, "by": 70, "do": "duel", "src": SRC},
]

_A = dict(SCHEDS_V80["tjorn"][(3, 13)])
# main 2026-12-01 23:0x: race.tree OFF on tjorn A. On the server our first two tjorn A builders take 0 steps before r40
# and start at r71-74 in all 48 games v66-v90 (every opponent), against 5 TF wins when they moved (v61-v63); the
# branches end "by" r50/r70 (docs/fable-o1-losses-2026-12-01.md). tjorn A is 0-37 vs top teams since v75.
# _A["race"] = dict(_A["race"], tree=True)
_A["tree"] = TREE_TJORN_A
SCHEDS_V84 = {"tjorn": {(3, 13): _A, (17, 13): SCHEDS_V80["tjorn"][(17, 13)]}}
