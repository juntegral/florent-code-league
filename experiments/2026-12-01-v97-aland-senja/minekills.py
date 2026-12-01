"""Mine kills in local replays (as ops/scoreboard.py K1_enemy_builders_killed / K1_mines_that_killed): per replay, our
team = the seat in the file name's cell (<slug>_<map>_<seat>_<bot>_s<seed>.replay26, gauntlet run.py), enemy builders
that died on our mines, the rounds and tiles, and whether they had just been thrown (moved >= 2 tiles onto it, C3).
  python3 -I minekills.py REPDIR [REPDIR ...]"""
import glob, os, sys, collections
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, ROOT + "/tools/replay")
import decode  # noqa: E402

tot = collections.Counter()
for d0 in sys.argv[1:]:
    for p in sorted(glob.glob(os.path.join(d0, "*.replay26"))):
        parts = os.path.basename(p).split("_")
        seat = parts[2]
        d = decode.decode(p, with_entities=True)
        life = {lf["id"]: lf for lf in d["lifetimes"]}
        ours = {e[2] for e in d["events"] if e[1] == "place" and e[3] == seat and e[4] == "mine"}
        k = []
        for e in d["events"]:
            if e[1] == "mine" and e[2] in ours and life.get(e[3], {}).get("team") not in (None, seat):
                lf = life[e[3]]
                pth = [lf["x"], lf["y"]]
                thrown = False
                prev = (lf["x"], lf["y"])
                for (R, x, y) in lf.get("path", []):
                    if R == e[0] and (x, y) == (e[4], e[5]):
                        thrown = max(abs(x - prev[0]), abs(y - prev[1])) >= 2
                    prev = (x, y)
                k.append((e[0], e[4], e[5], "T" if thrown else "w"))
        bot = parts[3]
        tot[(bot, "games")] += 1
        tot[(bot, "kills")] += len(k)
        print("%-40s mines %3d enemy builders killed %2d %s" % (os.path.basename(p), len(ours), len(k), k[:6]))
print(dict(tot))
