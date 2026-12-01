"""v89 dovre seat-B puppets from our server dovre seat-B losses v61-v63 (TF x1 = its 10 identical games, Merch x4,
Clankers x3, Coreflood, Fable), scripted with the gauntlet's mkpup_new.script (as experiments/2026-12-01-v87-sognefjord-clankers/mkpup87.py).
Writes puppets/<slug>_dovre_B.json.gz here (slug has no underscore: gauntlet run.py splits on it).
  python3 -I experiments/2026-12-01-v89-dovre/mkpup89.py REPLAYDIR"""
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
    "tf63_dovre_B": ("6eb1edb4-c5fd-413a-a20e-2e3187f91e7d_game_5", "B", 63),
    "mer61a_dovre_B": ("761c281b-c7b5-47d7-a248-3bbd6e68460c_game_3", "B", 61),
    "mer61b_dovre_B": ("a3025e1b-7e8d-42e9-8da2-fd04a67a310e_game_1", "B", 61),
    "mer61c_dovre_B": ("35eb7e0a-bd85-4670-a57e-2fe52ebd6a20_game_3", "B", 61),
    "mer61k_dovre_B": ("c309fb22-4484-4fbc-be15-491d10f3b3c7_game_3", "B", 61),
    "clk61a_dovre_B": ("70fd047a-2005-4c76-96b9-ba8b902c1067_game_5", "B", 61),
    "clk61b_dovre_B": ("4d0d85dc-7a9c-408d-bdf1-a6ae2ea56725_game_5", "B", 61),
    "clk61c_dovre_B": ("9a7dca9f-2d96-4ca1-a4dd-bc0dfd6add80_game_5", "B", 61),
    "cfd61_dovre_B": ("825301db-229a-4215-b56c-ed626cee1878_game_6", "B", 61),
    "fab61_dovre_B": ("3118cb40-dd02-4e6b-b20e-1ba8ddff2b7c_game_1", "B", 61),
}
rep = sys.argv[1]
os.makedirs(os.path.join(HERE, "puppets"), exist_ok=True)
for slug, (g, seat, ver) in sorted(CELLS.items()):
    p = os.path.join(rep, g + ".replay26")
    sc = script(p, seat)
    sc.update({"team": slug.split("_")[0], "map": "dovre", "seat": seat, "version": ver, "src": g[:8] + "_g" + g[-1]})
    z = gzip.compress(json.dumps(sc, separators=(",", ":")).encode(), 9, mtime=0)
    open(os.path.join(HERE, "puppets", slug + ".json.gz"), "wb").write(z)
    e, res = endnums(p)
    th = "B" if seat == "A" else "A"
    print("%s v%d %s %s r%d | us %s | them %s | bots=%d %dKB" % (slug, ver, sc["src"], res["win_condition"], res["turns"],
                                                                 e[seat], e[th], len(sc["bots"]), len(z) // 1024))
