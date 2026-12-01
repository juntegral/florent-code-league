"""v124 puppets (docs/build-v124-clankers-crossing-mines-2026-12-01.md): the enemy's side of server games, scripted with
the gauntlet's mkpup_new.script (as mkpup120.py). Clankers: newest losses of dovre seat A and tjorn seat B whose r0-3
raider crosses the corridor and spikes my core (ana/pergame.py). TF: newest games of the same cells, mine-aware
(TF senses our hidden mines on its next tile: "mineaware", as mkpup108.py).
Writes puppets/<slug>.json.gz here.
  python3 -I experiments/2026-12-01-v124-clankers-crossing/mkpup124.py REPLAYDIR [REPLAYDIR ...]"""
import gzip, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
NT = os.path.join(ROOT, "experiments", "2026-11-30-v77-newtf")
sys.path.insert(0, NT)
sys.path.insert(0, ROOT + "/tools/replay")
src = open(os.path.join(NT, "mkpup_new.py")).read()
src = src[:src.index("\ndef main()")]
G = {"__file__": os.path.join(NT, "mkpup_new.py"), "__name__": "mkpup_new"}
exec(compile(src, "mkpup_new.py", "exec"), G)
script, endnums = G["script"], G["endnums"]

# slug -> (game id, our seat, server version, mine-aware); ops/scoreboard_rows.jsonl.
CELLS = {
    "k78a_dovre_A": ("89cd9dda-bce6-435a-89f9-4f6092312410_game_5", "A", 78, False),
    "k78b_dovre_A": ("8922c67e-b6b7-404d-8e80-e61681922f27_game_1", "A", 78, False),
    "k80_dovre_A": ("93c558cc-570c-48cb-98aa-c7a93a8cb298_game_7", "A", 80, False),
    "k87_dovre_A": ("e2a75bea-48f2-4a8f-94fe-5b138cd7814d_game_1", "A", 87, False),
    "t88_dovre_A": ("9ccbafcd-9a5e-4d36-8607-793628ea1e13_game_4", "A", 88, True),
    "t85_dovre_A": ("5146ca76-70f4-4460-aafa-66da2f35816c_game_5", "A", 85, True),
    "k84_tjorn_B": ("a72de22d-2254-4559-9150-18fcf7f4ef53_game_6", "B", 84, False),
    "k85_tjorn_B": ("880a78d8-41e5-4675-96f3-8945f2c03d39_game_2", "B", 85, False),
    "k81_tjorn_B": ("ff943e9e-c2f2-4a3e-a5f4-ad5c8294fb78_game_7", "B", 81, False),
    "k80_tjorn_B": ("58cae630-0357-4d60-92b2-f951414fc5d7_game_3", "B", 80, False),
    "t88_tjorn_B": ("c6254c58-5910-4b3e-a7fe-8e66946004d2_game_3", "B", 88, True),
    "t87_tjorn_B": ("0b12a70d-fcd3-41c7-bd73-b974ae06bbc7_game_1", "B", 87, True),
    "k88_samso_A": ("f853df5a-96c6-4a0e-825e-19f49d84ec2f_game_1", "A", 88, False),
    "k87_samso_A": ("e2a75bea-48f2-4a8f-94fe-5b138cd7814d_game_2", "A", 87, False),
    "k87b_samso_A": ("6190dcc7-90c1-4a3d-807d-6144b44ee5dc_game_7", "A", 87, False),
    "k83_samso_A": ("8dfc4c50-b55b-4b9d-807f-2e3b47ea2b6f_game_1", "A", 83, False),
}


def find(g, dirs):
    for d in dirs:
        p = os.path.join(d, g + ".replay26")
        if os.path.exists(p):
            return p
    return None


def main():
    dirs = sys.argv[1:]
    os.makedirs(os.path.join(HERE, "puppets"), exist_ok=True)
    for slug, (g, seat, ver, aware) in sorted(CELLS.items()):
        p = find(g, dirs)
        if p is None:
            print(slug, "no replay", g)
            continue
        sc = script(p, seat)
        if aware:
            sc["mineaware"] = True
            sc["spikeaware"] = True     # v121: TF does not step into / stand in our spikes' reach
        sc.update({"team": slug.split("_")[0], "map": slug.split("_")[1], "seat": seat, "version": ver,
                   "src": g[:8] + "_g" + g[-1]})
        z = gzip.compress(json.dumps(sc, separators=(",", ":")).encode(), 9, mtime=0)
        open(os.path.join(HERE, "puppets", slug + ".json.gz"), "wb").write(z)
        e, res = endnums(p)
        th = "B" if seat == "A" else "A"
        print("%s v%d %s %s r%d | us %s | them %s | bots=%d %dKB" % (slug, ver, sc["src"], res["win_condition"], res["turns"],
                                                                     e[seat], e[th], len(sc["bots"]), len(z) // 1024))


if __name__ == "__main__":
    main()
