"""v127 fano puppets (Coreflood seat B, Pantheon seat A: teams whose walk opens the v127 gates on some server games), scripted as v123 (mkpup.script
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
    "cf61b_fano_B": ("825301db-229a-4215-b56c-ed626cee1878_game_5", "B", 61, "fano"),   # our W r187 (Coreflood, gate opens)
    "pan67a_fano_A": ("41e8bead-7e42-40c5-abac-e14da8b4e8c1_game_3", "A", 67, "fano"),  # our L r128 core (Pantheon)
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
    if slug.startswith("fabm"):
        sc["mineaware"] = True    # Fable attacks our mines on fano B (37 attacks in 4 server games, attacks.py)
    if slug.startswith("tf"):
        sc["mineaware"] = True    # v108: TF senses our hidden mines next to it
        sc["spikeaware"] = True   # v121: TF does not stand in our spikes' reach
    sc.update({"team": team, "map": mp, "seat": seat, "version": ver, "src": hit[0][:8] + "_g" + g[-1]})
    z = gzip.compress(json.dumps(sc, separators=(",", ":")).encode(), 9, mtime=0)
    open(os.path.join(HERE, "puppets", slug + ".json.gz"), "wb").write(z)
    s = sc["server"]
    print("%s v%d %s %s %s r%d Ti us %s them %s bots=%d lsd=%d %dKB" % (
        slug, ver, sc["src"], s["winner"], s["cond"], s["turns"], s["ti_us"], s["ti_them"], len(sc["bots"]), len(sc["lsd"]),
        len(z) // 1024))
