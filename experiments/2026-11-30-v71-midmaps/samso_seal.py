"""The samso seal (v71, gotland's form on samso's two 3-wide gaps at the ends of the diagonal wall, showmap.py samso):
seat A (core (3,5)) seals column 15 (rows 0-2, above wall (15,3)) and column 9 (rows 23-25, below wall (9,22)); spike in
the middle, barriers beside it, mines on both sides. Seat B by rotation (x, y) -> (25 - x, 25 - y). Not decoded from a
samso winner (no samso winner seals in our games): a transfer of TF's gotland seal (hypothesis).
  python3 -I samso_seal.py [A|AB]"""
import json, sys
A = [(16, 0), (16, 1), (16, 2), (15, 1, "s"), (15, 0, "b"), (15, 2, "b"), (14, 0), (14, 1), (14, 2),
     (10, 23), (10, 24), (10, 25), (9, 24, "s"), (9, 23, "b"), (9, 25, "b"), (8, 23), (8, 24), (8, 25)]


def rot(t):
    return (25 - t[0], 25 - t[1]) + tuple(t[2:])


v = [1000, [[3, 5], [list(t) for t in A]]]
if len(sys.argv) > 1 and sys.argv[1] == "AB":
    v.append([[21, 19], [list(rot(t)) for t in A]])
print(json.dumps(v))
