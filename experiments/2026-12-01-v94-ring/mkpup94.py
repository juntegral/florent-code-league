"""v94 puppets (ring / intercept on heimaey, hallands, samso, sognefjord) from the newest server losses (v67-v70),
scripted with experiments/2026-11-30-v77-newtf/mkpup_new.script (as mkpup91.py). Writes puppets/<slug>.json.gz here.
  python3 -I experiments/2026-12-01-v94-ring/mkpup94.py REPLAYDIR"""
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

# slug -> (game id, our seat, server version); ops/scoreboard_rows.jsonl, our losses v67-v70 (12-01 where there is one).
CELLS = {
    "pan68_heimaey_B": ("0acd7344-9f62-4abe-ae8a-41c7f25032da_game_7", "B", 68),
    "pan69_heimaey_B": ("6f255f50-6d28-48ed-8382-6bc5bdf8dab0_game_3", "B", 69),
    "pan67_heimaey_A": ("41e8bead-7e42-40c5-abac-e14da8b4e8c1_game_7", "A", 67),
    "pan68_hallands_B": ("0acd7344-9f62-4abe-ae8a-41c7f25032da_game_5", "B", 68),
    "pan69_hallands_B": ("6f255f50-6d28-48ed-8382-6bc5bdf8dab0_game_1", "B", 69),
    "pan67_hallands_A": ("41e8bead-7e42-40c5-abac-e14da8b4e8c1_game_5", "A", 67),
    "tf70_hallands_B": ("3da65e98-4869-4332-89d8-58f8549d0479_game_7", "B", 70),
    "tf67_hallands_B": ("a5a70b08-7a9c-4925-8bb1-0bb3f989dc32_game_6", "B", 67),
    "tf68_samso_A": ("69a51c58-8f53-483f-92ec-91c6573c56d6_game_2", "A", 68),
    "pan69_sognefjord_B": ("6f255f50-6d28-48ed-8382-6bc5bdf8dab0_game_4", "B", 69),
    "tf68_sognefjord_B": ("79969d56-b2c9-4960-bf49-6488e73a3281_game_2", "B", 68),
    "clk69_samso_A": ("14b78a7d-da60-43d6-9484-fe2bf10c2723_game_3", "A", 69),
    "clk68_samso_B": ("362ab945-139c-40de-b34d-370779adb6ae_game_7", "B", 68),
    "clk68_hallands_A": ("72ca7c3f-340c-4934-b7e2-b7439d774ea5_game_7", "A", 68),
    "clk69_hallands_B": ("5fae7dea-4064-44c8-8336-c1f14f2abebb_game_4", "B", 69),
    "clk69_heimaey_B": ("5fae7dea-4064-44c8-8336-c1f14f2abebb_game_6", "B", 69),
    "clk69_sognefjord_B": ("5fae7dea-4064-44c8-8336-c1f14f2abebb_game_7", "B", 69),
}
rep = sys.argv[1]
os.makedirs(os.path.join(HERE, "puppets"), exist_ok=True)
for slug, (g, seat, ver) in sorted(CELLS.items()):
    p = os.path.join(rep, g + ".replay26")
    sc = script(p, seat)
    sc.update({"team": slug.split("_")[0], "map": slug.split("_")[1], "seat": seat, "version": ver, "src": g[:8] + "_g" + g[-1]})
    z = gzip.compress(json.dumps(sc, separators=(",", ":")).encode(), 9, mtime=0)
    open(os.path.join(HERE, "puppets", slug + ".json.gz"), "wb").write(z)
    e, res = endnums(p)
    th = "B" if seat == "A" else "A"
    print("%s v%d %s %s r%d | us %s | them %s | bots=%d %dKB" % (slug, ver, sc["src"], res["win_condition"], res["turns"],
                                                                 e[seat], e[th], len(sc["bots"]), len(z) // 1024))
