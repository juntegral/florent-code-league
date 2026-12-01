"""Belt chain distances of a seat's base order, from a decoded local base game (seat A), at round R:
writes res/dist_<map>.json = {"r": R, "belts": [[x, y, kind, dir, d], ...]} (seat A tiles; seat B is the mirror).
usage: python3 mkdist.py DECODED.json MAP R"""
import json, os, sys
import ev113
import tour

dec = json.load(open(sys.argv[1]))
m, R = sys.argv[2], int(sys.argv[3])
belts, dist = tour.layout(dec, "A", ev113.CORES[m]["A"], R)
os.makedirs(os.path.join(ev113.HERE, "res"), exist_ok=True)
out = os.path.join(ev113.HERE, "res", "dist_%s.json" % m)
json.dump({"r": R, "belts": [[p[0], p[1], belts[p][0], belts[p][1], dist[p]] for p in sorted(belts)]}, open(out, "w"))
print(out, len(belts), "belts")
