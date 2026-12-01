"""v95 Clankers puppets: per (map, our seat) the newest server LOSS to Clankers (version >= 66) in which a Clankers mine
killed at least one of our builders (mines95.py census), scripted with the gauntlet's mkpup.script (as v87 mkpup87.py).
Writes puppets/clm<ver><seat>_<map>_<seat>.json.gz (slug without underscore) and prints the server numbers.
  python3 -I experiments/2026-12-01-v95-clankers-mines/mkpup95.py CENSUS.jsonl GAMES.json [--maps M ...]"""
import gzip
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT + "/tools/replay")
src = open(os.path.join(ROOT, "experiments", "2026-11-30-gauntlet", "mkpup.py")).read()
src = src[:src.rindex("\nmain()")]
G = {"__file__": os.path.join(ROOT, "experiments", "2026-11-30-gauntlet", "mkpup.py"), "__name__": "mkpup"}
exec(compile(src, "mkpup.py", "exec"), G)
script = G["script"]

census = [json.loads(l) for l in open(sys.argv[1])]
paths = {g[0]: g[5] for g in json.load(open(sys.argv[2]))}
maps = sys.argv[sys.argv.index("--maps") + 1:] if "--maps" in sys.argv else None
pick = {}
for o in census:
    if o["kind"] != "game" or o["res"] == 1 or o["ver"] < 66 or not o["our_bb_killed_by_mine"]:
        continue
    if maps and o["map"] not in maps:
        continue
    k = (o["map"], o["us"])
    if k not in pick or (o["ver"], o["gid"]) > (pick[k]["ver"], pick[k]["gid"]):
        pick[k] = o
os.makedirs(os.path.join(HERE, "puppets"), exist_ok=True)
for (m, seat), o in sorted(pick.items()):
    slug = "clm%d%s" % (o["ver"], seat.lower())
    sc = script(paths[o["gid"]], seat)
    sc.update({"team": slug, "map": m, "seat": seat, "version": o["ver"], "src": o["gid"][:8] + "_g" + o["gid"][-1]})
    z = gzip.compress(json.dumps(sc, separators=(",", ":")).encode(), 9, mtime=0)
    open(os.path.join(HERE, "puppets", "%s_%s_%s.json.gz" % (slug, m, seat)), "wb").write(z)
    print("%s_%s_%s %s v%d mines %d our builders killed by mine %d at %s" % (
        slug, m, seat, sc["src"], o["ver"], o["n_mines"], o["our_bb_killed_by_mine"], o["mine_kill_rounds"]))
