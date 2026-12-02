"""v129 tjorn puppets from server games (TF, Fable Maximus, O(1), Clankers) since our v81, scripted as v123 (mkpup.script
plus v122's "lsd" (launchers that vanished with no damage)) with the v108 / v121 flags: mineaware for TF, O(1) and Fable
(they attack our mines beside them), spikeaware for TF (it never stands in our spikes' reach). Writes puppets/<slug>.json.gz
here; played by pup_main129.py (= v126's pup_main126g.py + the lsd launchers of pup_main126.py).
  python3 -I experiments/2026-12-02-v129-tjorn-choke/mkpup129.py REPLAYDIR"""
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

# slug -> (game id, our seat, server version, map) (ops/scoreboard_rows.jsonl; all losses of ours unless noted)
CELLS = {
    "tf92a_tjorn_A": ("4d4f8383-5177-4106-ac5d-b72afcb67514_game_7", "A", 92, "tjorn"),   # L r1000 Ti
    "tf90a_tjorn_A": ("9d57f8e0-ab30-4e94-866b-1f0e60a785f0_game_6", "A", 90, "tjorn"),   # L r1000 Ti
    "tf84a_tjorn_A": ("75e6bb6b-7956-4749-8c42-74c422ff019a_game_5", "A", 84, "tjorn"),   # L r706 core
    "tf81a_tjorn_A": ("0120c4ad-8082-4d06-acef-231bfe466f72_game_6", "A", 81, "tjorn"),   # L r493 core
    "tf93a_tjorn_A": ("2bda05fc-9c96-4017-9e8a-411f73bf0aae_game_5", "A", 93, "tjorn"),   # W r1000 Ti (our win)
    "tf92b_tjorn_B": ("c7172bb1-c29a-4f7b-b17f-585fd134addc_game_2", "B", 92, "tjorn"),   # L r154 core
    "tf90b_tjorn_B": ("e979ee98-0fe8-4297-91dc-5842186df3e3_game_5", "B", 90, "tjorn"),   # L r554 core
    "fab88a_tjorn_A": ("4370b997-38e9-402f-a7bb-0fe2f134c7fe_game_4", "A", 88, "tjorn"),  # L r184 core
    "fab92b_tjorn_B": ("bd7db25e-ddf1-45b5-8feb-411d36b92887_game_3", "B", 92, "tjorn"),  # L r132 core
    "o188a_tjorn_A": ("340df196-7ec5-4b85-be3b-55e02b624fd0_game_5", "A", 88, "tjorn"),   # L r227 core
    "o193b_tjorn_B": ("3a8dc32c-90bf-4188-88bd-4ca9c12651bd_game_2", "B", 93, "tjorn"),   # L r186 core
    "clk92a_tjorn_A": ("d1819e6a-ee06-47c2-8847-d0cb35fb0454_game_5", "A", 92, "tjorn"),  # L r1000 Ti
    "clk93b_tjorn_B": ("18ba5403-a3d3-4689-b4d6-bc766a3627cb_game_6", "B", 93, "tjorn"),  # L r1000 Ti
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
    if slug.startswith(("tf", "o1", "fab")):
        sc["mineaware"] = True    # v108 TF / v123 O(1) / v126 Fable: they attack our mines next to them
    if slug.startswith("tf"):
        sc["spikeaware"] = True   # v121: TF does not stand in our spikes' reach
    sc.update({"team": team, "map": mp, "seat": seat, "version": ver, "src": hit[0][:8] + "_g" + g[-1]})
    z = gzip.compress(json.dumps(sc, separators=(",", ":")).encode(), 9, mtime=0)
    open(os.path.join(HERE, "puppets", slug + ".json.gz"), "wb").write(z)
    s = sc["server"]
    print("%s v%d %s %s %s r%d Ti us %s them %s bots=%d lsd=%d %dKB" % (
        slug, ver, sc["src"], s["winner"], s["cond"], s["turns"], s["ti_us"], s["ti_them"], len(sc["bots"]), len(sc["lsd"]),
        len(z) // 1024))
