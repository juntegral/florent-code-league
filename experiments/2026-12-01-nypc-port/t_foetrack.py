import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "bots", "v15"))
import foetrack as F


class Mem:
    def __init__(self, W, H, walls=()):
        self.W, self.H = W, H
        self.env = [1] * (W * H)
        self.bkind = [0] * (W * H)
        for x, y in walls:
            self.env[y * W + x] = 2


class B:
    pass


b = B()
b.mem = Mem(20, 20, walls=[(5, y) for y in range(0, 15)])
F.init(b, {"track": {"share": (50, 3)}})
# core report stamped r-1, then own sight at r
F.read_core(b, 10, (0, 0, 0, 8, 10, 1, 2))
F.note(b, 10, [(8, 10)])
F.note(b, 10, [(8, 11)])     # same round, another tile 1 away -> a second entry? (rule: an entry seen this round is another)
print("entries", [(e["p"], e["r"], len(e["h"])) for e in b.trk])
F.read_core(b, 11, (0, 0, 0, 8, 10, 1, 2))   # core's r10 tile again: already newer on board -> skipped
print("entries", [(e["p"], e["r"], len(e["h"])) for e in b.trk])
F.note(b, 11, [(8, 10)])
e = [e for e in b.trk if e["p"] == (8, 10)][0]
print("lingered", F.lingered(e))
crit = {(2, 3), (2, 17), (12, 10), (7, 10)}
print("still cands", F.cands(b, e, crit, 11))
F.note(b, 12, [(7, 10)])
e = [e for e in b.trk if e["p"] == (7, 10)][0]
print("moved west cands", F.cands(b, e, crit, 12), "lingered", F.lingered(e))
F.note(b, 13, [(6, 10)])
print("moved west again", F.cands(b, e, crit, 13))
F.note(b, 14, [(6, 11)])
print("moved south", F.cands(b, e, crit, 14))
print("foes r=20", F.foes(b, 20), "r=15", [x["p"] for x in F.foes(b, 15)])
