"""v122 sognefjord puppets from the server games after v83 (throw.raid hop live), scripted with the gauntlet's
mkpup.script (experiments/2026-11-30-gauntlet/mkpup.py; any result). Writes puppets/<slug>.json.gz here.
  python3 -I experiments/2026-12-01-v122-sognefjord-tf/mkpup122.py REPLAYDIR"""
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

# slug -> (game id, our seat, server version) (ops/scoreboard_rows.jsonl, sognefjord, version >= 83)
CELLS = {
    "tf84a_sognefjord_A": ("2c582c0b-2233-4b70-a0af-4af174b716e8_game_6", "A", 84),   # L r158 core
    "tf88a_sognefjord_A": ("9ccbafcd-9a5e-4d36-8607-793628ea1e13_game_7", "A", 88),   # L r908 core
    "tf85b_sognefjord_B": ("b5faf1f2-c047-464b-9704-b0f94eba907b_game_2", "B", 85),   # L r158 core
    "tf88b_sognefjord_B": ("c6254c58-5910-4b3e-a7fe-8e66946004d2_game_2", "B", 88),   # L r1000 Ti
    "clk88a_sognefjord_A": ("f853df5a-96c6-4a0e-825e-19f49d84ec2f_game_3", "A", 88),  # W r1000 Ti
    "clk87a_sognefjord_A": ("e2a75bea_game_4", "A", 87),                              # L r1000 Ti (id prefix)
    "clk84a_sognefjord_A": ("64b681ae-ca7b-4617-836f-cd59eed488c6_game_7", "A", 84),  # W r1000 Ti
}
decode = G["decode"]


def lsd(path, us):
    """v122: the puppet team's launchers that vanished with no damage that round or the one before (self-destructed or
    destroyed by their own builder): [built round, removed round, x, y] (pup_main122.py keeps the same lifetime)."""
    TM = "B" if us == "A" else "A"
    d = decode.decode(path, with_entities=True)
    life = d["lifetimes"]
    life = life.values() if isinstance(life, dict) else life
    dmg = {(e[0], e[2]) for e in d["events"] if e[1] == "damage"}
    return [[L["born"], L["died"], L["x"], L["y"]] for L in life
            if L["team"] == TM and L["kind"] == "launcher" and L["died"] is not None
            and (L["died"], L["id"]) not in dmg and (L["died"] - 1, L["id"]) not in dmg]


rep = sys.argv[1]
names = os.listdir(rep)
os.makedirs(os.path.join(HERE, "puppets"), exist_ok=True)
for slug, (g, seat, ver) in sorted(CELLS.items()):
    hit = [n for n in names if n.startswith(g[:8]) and n.endswith(g[-6:] + ".replay26")]
    if not hit:
        print(slug, "no replay")
        continue
    p = os.path.join(rep, hit[0])
    sc = script(p, seat)
    sc["lsd"] = lsd(p, seat)
    sc.update({"team": slug[:3], "map": "sognefjord", "seat": seat, "version": ver, "src": hit[0][:8] + "_g" + g[-1]})
    z = gzip.compress(json.dumps(sc, separators=(",", ":")).encode(), 9, mtime=0)
    open(os.path.join(HERE, "puppets", slug + ".json.gz"), "wb").write(z)
    s = sc["server"]
    print("%s v%d %s %s %s r%d Ti us %s them %s bots=%d lsd=%d %dKB" % (
        slug, ver, sc["src"], s["winner"], s["cond"], s["turns"], s["ti_us"], s["ti_them"], len(sc["bots"]), len(sc["lsd"]),
        len(z) // 1024))
