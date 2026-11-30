"""TF on gotland (our server games v46+): TF's mine / barrier / spike tiles by TF's seat (first 200 rounds), the mine
events that killed our builders, and our builders' death rounds. python3 -I tfmines.py [MAP] [OPP]"""
import collections, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
MAP = sys.argv[1] if len(sys.argv) > 1 else "gotland"
OPP = sys.argv[2] if len(sys.argv) > 2 else "TF"
sys.argv = [sys.argv[0], MAP, "46", OPP]
import srv
seen = set()
for r, p, d in srv.games():
    us = r["seat"]
    th = "B" if us == "A" else "A"
    key = (th, r["version"])
    if th in seen:
        continue
    seen.add(th)
    pl = collections.defaultdict(list)
    for e in d["events"]:
        if e[0] > 200:
            break
        if e[1] == "place" and e[3] == th and e[4] in ("mine", "barrier", "spike", "launcher"):
            pl[e[4]].append((e[0], e[5], e[6]))
    mk = [(e[0], e[4], e[5]) for e in d["events"] if e[1] == "mine"]
    ours = [(e[0], e[5], e[6]) for e in d["events"] if e[1] == "remove" and e[3] == us and e[4] == "builder_bot"]
    print("== %s %s seat %s (us %s) %s" % (MAP, r["opp"], th, us, r["gid"][:8]))
    for k, v in pl.items():
        print("  %s: %s" % (k, " ".join("r%d(%d,%d)" % x for x in v)))
    print("  mine events: %s" % " ".join("r%d(%s,%s)" % x for x in mk[:20]))
    print("  our builders died: %s" % " ".join("r%d(%d,%d)" % x for x in ours[:20]))
