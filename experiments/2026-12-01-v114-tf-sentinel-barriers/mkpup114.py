"""v114 TF puppets from the newest server core losses on the walkable cells this build works (hallands B, fano B,
tjorn A / B), scripted with the gauntlet's mkpup_new.script (as v93 mkpup93.py). Writes puppets/<slug>.json.gz here.
  python3 -I experiments/2026-12-01-v114-tf-sentinel-barriers/mkpup114.py REPLAYDIR"""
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

# slug -> (game id, our seat, server version); TF core losses, ops/scoreboard_rows.jsonl (newest per cell first).
CELLS = {
    "tf78_hallands_B": ("0a7ed489-806b-418a-9433-19115f08e0a2_game_3", "B", 78),   # r218 core
    "tf77_hallands_B": ("1ef28708-e83c-4405-9bd4-05c9c0af5111_game_7", "B", 77),   # r502 core (v70-v77 the same game)
    "tf78_fano_B": ("0a7ed489-806b-418a-9433-19115f08e0a2_game_6", "B", 78),       # r187 core
    "tf77_tjorn_B": ("1ef28708-e83c-4405-9bd4-05c9c0af5111_game_4", "B", 77),      # r154 core
    "tf78_tjorn_A": ("262055f9-5804-4974-aae3-19e9fc594a0e_game_6", "A", 78),      # r706 core
    "tf78b_tjorn_A": ("5c790319-756f-4877-a131-e46d53c8865f_game_2", "A", 78),     # r493 core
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
