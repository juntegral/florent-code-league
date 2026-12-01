"""Server fano games (v93 decode list): do our own mines stand on the open neighbours / way to the centre Ti ores?
Seat A: v64 choke tiles (9,3) (9,4) (10,4) (8,4) close x=9 at y=3-4 (walls (9,2) (9,5)): the way east to (11,5).
Seat B: v70 land tiles (11,4) (12,5) are 2 of the 3 open neighbours of (11,5) ((10,5) is a wall).
Per game: our mines alive at r30 / r100 on those tiles, mines laid in all, our harvesters on (11,5) / (4,10) (round),
the enemy's harvesters there (round), result.   python3 -I block.py LIST DECDIR"""
import collections, json, os, sys

TILES = {"A": {(9, 3), (9, 4), (10, 4), (8, 4)}, "B": {(11, 4), (12, 5)}}
lst, dd = sys.argv[1], sys.argv[2]
agg = collections.defaultdict(list)
for l in open(lst):
    p = l.split()
    if len(p) < 6:
        continue
    mid, g, opp, seat, res, ver = p[:6]
    f = os.path.join(dd, "%s_%s.json" % (mid, g))
    if not os.path.exists(f):
        continue
    d = json.load(open(f))
    us = seat
    def alive(e, r):
        return e["born"] <= r and (e["died"] is None or e["died"] > r)
    ms = [e for e in d["lifetimes"] if e["team"] == us and e["kind"] == "mine"]
    a30 = sum(alive(e, 30) for e in ms if (e["x"], e["y"]) in TILES[seat])
    a100 = sum(alive(e, 100) for e in ms if (e["x"], e["y"]) in TILES[seat])
    hv = lambda t: min([e["born"] for e in d["lifetimes"] if e["team"] == t and e["kind"] == "harvester"
                        and (e["x"], e["y"]) in ((11, 5), (4, 10))] or [None])
    them = "B" if us == "A" else "A"
    agg[(opp, seat)].append((a30, a100, len(ms), hv(us), hv(them), res))
for k in sorted(agg):
    v = agg[k]
    print("%-10s %s n=%2d  blocking mines alive r30 avg %.1f r100 avg %.1f | mines laid avg %.0f | our centre harv %d/%d games | theirs %d/%d | W %d" % (
        k[0], k[1], len(v), sum(x[0] for x in v) / len(v), sum(x[1] for x in v) / len(v), sum(x[2] for x in v) / len(v),
        sum(x[3] is not None for x in v), len(v), sum(x[4] is not None for x in v), len(v), sum(x[5] == "1" for x in v)))
