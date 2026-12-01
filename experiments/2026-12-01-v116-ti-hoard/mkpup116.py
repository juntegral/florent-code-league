"""v116 puppets from the server Ti-hoard losses (docs/build-v116-ti-hoard-2026-12-01.md 1), scripted with the gauntlet's
mkpup_new.script (as v107 mkpup107.py). Writes puppets/<slug>.json.gz here.
  python3 -I experiments/2026-12-01-v116-ti-hoard/mkpup116.py REPLAYDIR"""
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

# slug -> (game id, our seat, server version): hoard losses vs Clankers (ops/scoreboard_rows.jsonl, newest per cell).
CELLS = {
    "clk80_tjorn_B": ("58cae630-0357-4d60-92b2-f951414fc5d7_game_3", "B", 80),
    "clk79_tjorn_B": ("15479002-bf49-470e-8dc0-eb04314d7062_game_1", "B", 79),
    "clk80_dovre_B": ("58cae630-0357-4d60-92b2-f951414fc5d7_game_7", "B", 80),
    "clk79_dovre_B": ("15479002-bf49-470e-8dc0-eb04314d7062_game_5", "B", 79),
    "clk78_dovre_B": ("18d441b7-beff-44fc-9810-e5fb09aaca4a_game_3", "B", 78),
    "clk78_dovre_A": ("65f87ae0-15d0-4081-9372-e0948c7b0336_game_1", "A", 78),
    "clk78_fano_A": ("65f87ae0-15d0-4081-9372-e0948c7b0336_game_3", "A", 78),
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
