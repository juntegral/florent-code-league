"""v93 fano puppets from the newest server losses (Clankers A v69/v68, B v69 x2; TF A v68, B v70/v68; Pantheon A v67;
Merch B v61; Coreflood A v61), scripted with the gauntlet's mkpup_new.script (as v91 mkpup91.py).
Writes puppets/<slug>.json.gz here (slug has no underscore in the team part: gauntlet run.py splits on it).
  python3 -I experiments/2026-12-01-v93-fano/mkpup93.py REPLAYDIR"""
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

# slug -> (game id, our seat, server version); fano losses, ver >= 61, ops/scoreboard_rows.jsonl (newest per cell).
CELLS = {
    "clk69_fano_A": ("14b78a7d-da60-43d6-9484-fe2bf10c2723_game_7", "A", 69),
    "clk68_fano_A": ("72ca7c3f-340c-4934-b7e2-b7439d774ea5_game_5", "A", 68),
    "clk69_fano_B": ("5fae7dea-4064-44c8-8336-c1f14f2abebb_game_2", "B", 69),
    "clkb69_fano_B": ("268cf7e9-2e35-4fb8-8610-79159ff5b2b4_game_4", "B", 69),
    "tf68_fano_A": ("69a51c58-8f53-483f-92ec-91c6573c56d6_game_6", "A", 68),
    "tf70_fano_B": ("3da65e98-4869-4332-89d8-58f8549d0479_game_2", "B", 70),
    "tf68_fano_B": ("0f9416aa-0533-46d3-9b6d-bce380b5b582_game_4", "B", 68),
    "pan67_fano_A": ("41e8bead-7e42-40c5-abac-e14da8b4e8c1_game_3", "A", 67),
    "mer61_fano_B": ("761c281b-c7b5-47d7-a248-3bbd6e68460c_game_2", "B", 61),
    "cfd61_fano_A": ("f9d960cb-4ad4-49b5-8d16-a1679b94faf4_game_5", "A", 61),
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
