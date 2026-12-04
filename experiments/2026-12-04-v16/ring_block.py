import sys, os
sys.path.insert(0, "/home/user/florent-code-league/tools/replay")
from render import Game
for p in sorted(sys.argv[1:]):
    us = p[-5]; th = "B" if us == "A" else "A"
    try: g = Game(p)
    except Exception: continue
    R = g.d["rounds"]; n = len(R) - 1
    cx, cy = next(tuple(k["pos"]) for k in g.d["header"]["cores"] if k["team"] == us)
    ring = {(cx - 1, cy), (cx - 1, cy + 1), (cx + 2, cy), (cx + 2, cy + 1), (cx, cy - 1), (cx + 1, cy - 1), (cx, cy + 2), (cx + 1, cy + 2)}
    blocked_rounds = 0; first = None; inc = 0; worst = 0
    for r in range(0, n, 5):
        ents = g.entities(r)
        nb = sum(1 for e in ents if e["team"] == th and (e["x"], e["y"]) in ring)
        worst = max(worst, nb)
        if nb >= 3:
            blocked_rounds += 5; first = first or r
            if r + 5 <= n: inc += R[r + 5][us]["titanium_collected"] - R[r][us]["titanium_collected"]
    if worst >= 3:
        print("%-26s enemy pieces on our 8 inlets: max %d, >=3 for %d rounds from r%s, our income then %.1f/round, end coll %d vs %d" % (os.path.basename(p), worst, blocked_rounds, first, inc / max(1, blocked_rounds), R[n][us]["titanium_collected"], R[n][th]["titanium_collected"]))
