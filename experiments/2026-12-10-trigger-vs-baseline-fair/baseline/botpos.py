"""Builder positions of one team every K rounds: python3 -I out/botpos.py REPLAY TEAM R0 R1 [K]"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools", "replay"))
from render import Game
g = Game(sys.argv[1]); t = sys.argv[2]; r0, r1 = int(sys.argv[3]), int(sys.argv[4]); k = int(sys.argv[5]) if len(sys.argv) > 5 else 10
for r in range(r0, min(r1, g.turns - 1) + 1, k):
    b = sorted((e["id"] % 100000, e["x"], e["y"]) for e in g.entities(r) if e["team"] == t and e["kind"] == "builder_bot")
    print(r, " ".join("%d:(%d,%d)" % x for x in b))
