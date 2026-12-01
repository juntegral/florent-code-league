"""The tiles my own lines use (conveyors / splitters / harvesters placed by r<=RMAX) per (map, seat), from local base
games (run72.py replays of V75: SCR/rep/<map>_s<seed>_<A>_<B>.replay26 where the seat's folder is v75 / v75nv), so the
v76 mine lists leave them free (a mine there made the chain plan go round it: hr1 / hr3 lost every game to V75 / RUSHT /
CUTT, our harvesters r200 1-4; hallands seat A's line (4,6)-(4,10) for the harvester (5,13) was never built).
  python3 -I lines76.py SCR/rep RMAX > ourlines.json"""
import glob, json, os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402
rep, rmax = sys.argv[1], int(sys.argv[2])
out = {}
for p in sorted(glob.glob(os.path.join(rep, "*.replay26"))):
    m, s, a, b = os.path.basename(p)[:-9].split("_", 3)
    if m not in ("hallands", "samso"):
        continue
    seats = [t for t, f in (("A", a), ("B", b)) if f in ("v75", "v75nv")]
    if not seats:
        continue
    d = decode.decode(p)
    for t in seats:
        k = "%s %s" % (m, t)
        c = out.setdefault(k, {})
        for e in d["events"]:
            if e[0] > rmax:
                break
            if e[1] == "place" and e[3] == t and e[4] in ("conveyor", "splitter", "harvester"):
                kk = "%d,%d" % (e[5], e[6])
                c[kk] = c.get(kk, 0) + 1
print(json.dumps(out, sort_keys=True))
