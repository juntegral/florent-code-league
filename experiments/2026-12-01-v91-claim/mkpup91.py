"""v91 andoya TF puppets from the newest server losses (B: v69 r151 core, the 23 identical games; A: v66 r127 core).
Clankers x3, Coreflood, Fable), scripted with the gauntlet's mkpup_new.script (as experiments/2026-12-01-v87-sognefjord-clankers/mkpup87.py).
Writes puppets/<slug>_dovre_B.json.gz here (slug has no underscore: gauntlet run.py splits on it).
  python3 -I experiments/2026-12-01-v91-claim/mkpup91.py REPLAYDIR"""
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

# slug -> (game id, our seat, server version); dovre seat-B losses, ver >= 61, ops/scoreboard_rows.jsonl.
# TF v55-v63: 10 games, one game (same Ti every 50 rounds: 2,290 / 3,800) - 6eb1edb4 stands for them.
CELLS = {
    "tf69_andoya_B": ("6d8434ce-73ea-499b-a82d-0b26bc0c7edd_game_1", "B", 69),
    "tf66_andoya_A": ("2496f76c-c8c8-419c-8212-a5455cdbe871_game_3", "A", 66),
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
