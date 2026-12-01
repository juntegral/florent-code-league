"""v106 puppet from the server game the user pointed at (6ffd100a g6, hallands, our seat B, v78, Clankers: a builder parked
at (23,26) against a wall with spikes on its other sides, cutting our main line), scripted with
experiments/2026-11-30-v77-newtf/mkpup_new.script (as mkpup94.py). Writes puppets/<slug>.json.gz here.
  python3 -I experiments/2026-12-01-v106-trunk-defence/mkpup106.py REPLAYDIR"""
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

# slug -> (game id, our seat, server version); ops/scoreboard_rows.jsonl (v78, result 0).
CELLS = {
    "clk78_hallands_B": ("6ffd100a-bff9-420d-800c-cc6e39cfd8e5_game_6", "B", 78),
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
