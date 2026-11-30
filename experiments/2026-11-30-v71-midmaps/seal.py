"""The gotland seal as a land.mines value (JSON): TF's seat-A order (decoded, tfmines.py on 2230afc4: r9-75 mines,
spikes (1,13) (11,1), barriers (2,13) (0,13) (11,0) (11,2) on the two 3-wide corridors), seat B by the map's rotation
(x, y) -> (35 - x, 35 - y) (checked against TF's seat-B tiles in 07e44ff8). python3 -I seal.py [inside]"""
import json, sys
A = [(3, 6), (3, 7), (1, 6), (12, 0), (2, 14), (1, 14), (12, 1), (0, 14), (12, 2), (1, 13, "s"), (11, 1, "s"),
     (2, 13, "b"), (11, 0, "b"), (0, 13, "b"), (0, 12), (2, 12), (1, 12), (11, 2, "b"), (10, 1), (10, 0), (10, 2), (2, 10)]
if len(sys.argv) > 1 and sys.argv[1] == "noinside":
    A = [t for t in A if t[:2] not in ((3, 6), (3, 7), (1, 6), (2, 10))]


def rot(t):
    return (35 - t[0], 35 - t[1]) + tuple(t[2:])


print(json.dumps([1000, [[2, 2], [list(t) for t in A]], [[32, 32], [list(rot(t)) for t in A]]]))
