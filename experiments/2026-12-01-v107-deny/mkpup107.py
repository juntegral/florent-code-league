"""v107 tjorn puppets from the newest server losses (server v77-v78: Clankers seat B x2 Ti race, TF seat B r154 core,
TF / Clankers seat A), scripted with the gauntlet's mkpup_new.script (as v93 mkpup93.py).
Writes puppets/<slug>.json.gz here (slug has no underscore in the team part: gauntlet run.py splits on it).
  python3 -I experiments/2026-12-01-v107-deny/mkpup107.py REPLAYDIR"""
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

# slug -> (game id, our seat, server version); tjorn losses, ops/scoreboard_rows.jsonl (newest per cell).
CELLS = {
    "clk78_tjorn_B": ("2f87da7b-22be-49d4-ad56-0f9ac081b0b0_game_5", "B", 78),
    "clk78b_tjorn_B": ("6ffd100a-bff9-420d-800c-cc6e39cfd8e5_game_3", "B", 78),
    "tf77_tjorn_B": ("1ef28708-e83c-4405-9bd4-05c9c0af5111_game_4", "B", 77),
    "tf78_tjorn_A": ("262055f9-5804-4974-aae3-19e9fc594a0e_game_6", "A", 78),
    "clk78_tjorn_A": ("65f87ae0-15d0-4081-9372-e0948c7b0336_game_5", "A", 78),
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
