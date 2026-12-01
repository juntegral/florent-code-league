"""v82 sognefjord puppets from our server sognefjord losses v58-v61 to the top 7 (scripted with the gauntlet's mkpup_new.script, as
experiments/2026-11-30-v78-cells/mkpup78.py). Writes puppets/<team>_sognefjord_<our seat>.json.gz here.
  python3 -I experiments/2026-12-01-v82-sognefjord/mkpup82.py REPLAYDIR"""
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

# slug -> (game id, our seat, server version); the newest loss per (team, our seat), v55-v60 (scoreboard_rows)
CELLS = {
    "tf_sognefjord_A": ("6ae784ed-4b82-409e-98f4-0a2244999cc3_game_2", "A", 61),
    "tf_sognefjord_B": ("5fa0e69a-b312-4e17-9c53-0fd9f9610b03_game_6", "B", 61),
    "clankers_sognefjord_B": ("884c5a09-75ad-4131-8f9c-8426dac793d1_game_2", "B", 61),
    "coreflood_sognefjord_A": ("7cbefafc-35f3-45c9-9572-cd58b1fe789c_game_3", "A", 61),
    "coreflood_sognefjord_B": ("0f97d8b8-be2d-44ab-9a09-6d19db32d036_game_1", "B", 61),
    "fable_sognefjord_A": ("ca6e028a-1b6f-4f76-b4d8-de69d8f3e440_game_6", "A", 59),
    "fable_sognefjord_B": ("3118cb40-dd02-4e6b-b20e-1ba8ddff2b7c_game_5", "B", 61),
    "merch_sognefjord_A": ("70fe43ff-fafe-42b2-949b-04e0da17b260_game_5", "A", 58),
    "merch_sognefjord_B": ("ee7c3508-98ad-41ab-96b3-462933ba4ee5_game_7", "B", 60),
    "o1_sognefjord_A": ("35213180-28e4-4d14-bc18-a3491b0caccc_game_5", "A", 59),
    "o1_sognefjord_B": ("2991586a-2549-4941-b1d7-5f70d369bb7b_game_3", "B", 58),
}
rep = sys.argv[1]
os.makedirs(os.path.join(HERE, "puppets"), exist_ok=True)
for slug, (g, seat, ver) in sorted(CELLS.items()):
    p = os.path.join(rep, g + ".replay26")
    sc = script(p, seat)
    sc.update({"team": slug.split("_")[0], "map": "sognefjord", "seat": seat, "version": ver, "src": g[:8] + "_g" + g[-1]})
    z = gzip.compress(json.dumps(sc, separators=(",", ":")).encode(), 9, mtime=0)
    open(os.path.join(HERE, "puppets", slug + ".json.gz"), "wb").write(z)
    e, res = endnums(p)
    th = "B" if seat == "A" else "A"
    print("%s v%d %s %s r%d | us %s | them %s | bots=%d %dKB" % (slug, ver, sc["src"], res["win_condition"], res["turns"],
                                                                 e[seat], e[th], len(sc["bots"]), len(z) // 1024))
