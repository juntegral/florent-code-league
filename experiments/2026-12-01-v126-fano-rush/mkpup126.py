"""v126 fano puppets from server games (TF, Fable Maximus, O(1), Clankers) since our v88, scripted as v123 (mkpup.script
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
    "fab92b_fano_B": ("bd7db25e-ddf1-45b5-8feb-411d36b92887_game_5", "B", 92, "fano"),   # L r1000 Ti 280/9,480
    "fab90b_fano_B": ("65e7ca72-259c-4d0a-a3b9-ea4bc787108e_game_1", "B", 90, "fano"),   # L r187 core
    "o192b_fano_B": ("55da9aeb-cca6-415d-929b-5b03dc1a2b3f_game_3", "B", 92, "fano"),    # L r134 core (2/5 same)
    "o192c_fano_B": ("bb619363-9785-46e9-85b7-9462e70d1e2f_game_5", "B", 92, "fano"),    # L r190 core (3/5 like it)
    "tf92b_fano_B": ("c7172bb1-c29a-4f7b-b17f-585fd134addc_game_5", "B", 92, "fano"),    # L r211 core
    "tf90b_fano_B": ("71e53ef9-90ac-44e5-a95b-063008623177_game_6", "B", 90, "fano"),    # L r122 core
    "tf90a_fano_A": ("3f21738c-6317-4cff-8811-e7f33de596fb_game_5", "A", 90, "fano"),    # L r117 core
    "fab92a_fano_A": ("8eb799a5-f85e-4972-b6f2-7321fc079e97_game_1", "A", 92, "fano"),   # W r288 core (our win)
    "o188a_fano_A": ("340df196-7ec5-4b85-be3b-55e02b624fd0_game_3", "A", 88, "fano"),    # L r264 core
    "fabm92b_fano_B": ("bd7db25e-ddf1-45b5-8feb-411d36b92887_game_5", "B", 92, "fano"),  # = fab92b, mine-aware
    "fabm90b_fano_B": ("65e7ca72-259c-4d0a-a3b9-ea4bc787108e_game_1", "B", 90, "fano"),  # = fab90b, mine-aware
    "clk92b_fano_B": ("d85551c5-a9e4-4a3c-b9c4-dc42b3842d7b_game_3", "B", 92, "fano"),   # L r1000 Ti
    "clk90a_fano_A": ("7b920e9c-a8eb-4e19-9ff5-d59ff03a3d16_game_4", "A", 90, "fano"),   # L r1000 Ti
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
