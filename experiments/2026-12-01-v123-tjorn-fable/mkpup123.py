"""v123 tjorn puppets from server games (Fable Maximus, O(1), TF) since our v87, scripted with the gauntlet's mkpup.script
plus v122's "lsd" (launchers that vanished with no damage). Writes puppets/<slug>.json.gz here.
  python3 -I experiments/2026-12-01-v123-tjorn-fable/mkpup123.py REPLAYDIR"""
import gzip
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
GA = os.path.join(ROOT, "experiments", "2026-11-30-gauntlet")
sys.path.insert(0, ROOT + "/tools/replay")
src = open(os.path.join(GA, "mkpup.py")).read()
src = src[:src.rindex("\nmain()")]
G = {"__file__": os.path.join(GA, "mkpup.py"), "__name__": "mkpup"}
exec(compile(src, "mkpup.py", "exec"), G)
script = G["script"]
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-12-01-v122-sognefjord-tf"))
src2 = open(os.path.join(ROOT, "experiments", "2026-12-01-v122-sognefjord-tf", "mkpup122.py")).read()
lsd_src = src2[src2.index("def lsd("):src2.index("\nrep = sys.argv[1]")]
G2 = {"decode": G["decode"]}
exec(compile(lsd_src, "mkpup122.py", "exec"), G2)
lsd = G2["lsd"]

# slug -> (game id, our seat, server version, map) (ops/scoreboard_rows.jsonl)
CELLS = {
    "fab90b_tjorn_B": ("65e7ca72-259c-4d0a-a3b9-ea4bc787108e_game_3", "B", 90, "tjorn"),   # L r132 core (3/3 same)
    "fab88a_tjorn_A": ("4370b997-38e9-402f-a7bb-0fe2f134c7fe_game_4", "A", 88, "tjorn"),   # L r184 core (2/2 same)
    "o1_90b_tjorn_B": ("3a81d4fa-cd2a-4c14-a6fd-37a8c62b0f6f_game_1", "B", 90, "tjorn"),   # L r210 core (3/3 same)
    "o1_88a_tjorn_A": ("340df196-7ec5-4b85-be3b-55e02b624fd0_game_5", "A", 88, "tjorn"),   # L r227 core (2/2 same)
    "tf90a_tjorn_A": ("3f21738c-6317-4cff-8811-e7f33de596fb_game_7", "A", 90, "tjorn"),    # L r1000 Ti
    "tf90b_tjorn_B": ("71e53ef9-90ac-44e5-a95b-063008623177_game_3", "B", 90, "tjorn"),    # L r154 core
    # for the next build (docs/fable-o1-losses-2026-12-01.md 3, D): dovre A, Fable's late sentinel siege; TF won there
    "fab88a_dovre_A": ("4370b997-38e9-402f-a7bb-0fe2f134c7fe_game_1", "A", 88, "dovre"),   # L r338 core (3/4 same)
    "tf88a_dovre_A": ("9ccbafcd-9a5e-4d36-8607-793628ea1e13_game_4", "A", 88, "dovre"),    # W r1000 Ti
}


rep = sys.argv[1]
names = os.listdir(rep)
os.makedirs(os.path.join(HERE, "puppets"), exist_ok=True)
for slug, (g, seat, ver, mp) in sorted(CELLS.items()):
    hit = [n for n in names if n.startswith(g[:8]) and n.endswith(g[-6:] + ".replay26")]
    if not hit:
        print(slug, "no replay")
        continue
    p = os.path.join(rep, hit[0])
    sc = script(p, seat)
    sc["lsd"] = lsd(p, seat)
    team = slug.split("_")[0][:-3]
    sc.update({"team": team, "map": mp, "seat": seat, "version": ver, "src": hit[0][:8] + "_g" + g[-1]})
    z = gzip.compress(json.dumps(sc, separators=(",", ":")).encode(), 9, mtime=0)
    open(os.path.join(HERE, "puppets", slug + ".json.gz"), "wb").write(z)
    s = sc["server"]
    print("%s v%d %s %s %s r%d Ti us %s them %s bots=%d lsd=%d %dKB" % (
        slug, ver, sc["src"], s["winner"], s["cond"], s["turns"], s["ti_us"], s["ti_them"], len(sc["bots"]), len(sc["lsd"]),
        len(z) // 1024))
