"""v87 sognefjord puppets from our server sognefjord losses v62-v64 (after the v82 Fable opening went up): Clankers x5,
Fable Maximus x1, Pantheon x1 (scripted with the gauntlet's mkpup_new.script, as experiments/2026-12-01-v82-sognefjord/mkpup82.py).
Writes puppets/<slug>_sognefjord_<our seat>.json.gz here (slug has no underscore: gauntlet run.py splits on it).
  python3 -I experiments/2026-12-01-v87-sognefjord-clankers/mkpup87.py REPLAYDIR"""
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

# slug -> (game id, our seat, server version); every sognefjord loss with ver >= 62 in ops/scoreboard_rows.jsonl
CELLS = {
    "clk62a_sognefjord_A": ("649ceb10-e5f0-45bd-8766-d216128d4fab_game_7", "A", 62),
    "clk63a_sognefjord_A": ("0f8622ff-d82d-45eb-afc0-e6d1df9c05fc_game_2", "A", 63),
    "clk64a_sognefjord_A": ("6402d480-55f2-405f-bbc1-e4717fbefa37_game_4", "A", 64),
    "clk62b_sognefjord_B": ("335d8000-0e1c-4b66-b57a-ff643dc93051_game_6", "B", 62),
    "clk64b_sognefjord_B": ("ad7f8b4c-c1c7-4176-a28e-b340fb7be06b_game_3", "B", 64),
    "fab62a_sognefjord_A": ("a4af9fa7-85af-493f-b7cc-807098325457_game_4", "A", 62),
    "pan62b_sognefjord_B": ("24ad9a92-c871-4a8f-a799-9560c0220d31_game_3", "B", 62),
}
# "r" puppets: the same script + pup_main REACT (reach 8, at most 1 enemy spike beside the counter-spike tile): server
# Clankers killed our raid spikes with counter-spikes in 10-20 rounds (docs/build-v87-sognefjord-clankers-2026-12-01.md 1).
REACT = (8, 1)
rep = sys.argv[1]
os.makedirs(os.path.join(HERE, "puppets"), exist_ok=True)
for slug, (g, seat, ver) in sorted(CELLS.items()):
    p = os.path.join(rep, g + ".replay26")
    sc = script(p, seat)
    sc.update({"team": slug.split("_")[0], "map": "sognefjord", "seat": seat, "version": ver, "src": g[:8] + "_g" + g[-1]})
    z = gzip.compress(json.dumps(sc, separators=(",", ":")).encode(), 9, mtime=0)
    open(os.path.join(HERE, "puppets", slug + ".json.gz"), "wb").write(z)
    t, rest = slug.split("_", 1)
    sc = dict(sc, react=list(REACT), team=t + "r")
    z = gzip.compress(json.dumps(sc, separators=(",", ":")).encode(), 9, mtime=0)
    open(os.path.join(HERE, "puppets", t + "r_" + rest + ".json.gz"), "wb").write(z)
    e, res = endnums(p)
    th = "B" if seat == "A" else "A"
    print("%s v%d %s %s r%d | us %s | them %s | bots=%d %dKB" % (slug, ver, sc["src"], res["win_condition"], res["turns"],
                                                                 e[seat], e[th], len(sc["bots"]), len(z) // 1024))
