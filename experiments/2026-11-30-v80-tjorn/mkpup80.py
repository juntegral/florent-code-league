"""v80 tjorn puppets from our server tjorn losses v55-v60 to the top 7 (scripted with the gauntlet's mkpup_new.script, as
experiments/2026-11-30-v78-cells/mkpup78.py). Writes puppets/<team>_tjorn_<our seat>.json.gz here.
  python3 -I experiments/2026-11-30-v80-tjorn/mkpup80.py REPLAYDIR"""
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
    "tf_tjorn_A": ("373100f4-09f8-4279-a9d7-c5e1a2b6857f_game_4", "A", 58),
    "tf_tjorn_B": ("a9ae8a6e-f671-4551-b52b-71971ea607f6_game_1", "B", 59),
    "tfx_tjorn_B": ("6db8ad1b-c267-47e1-94d9-1ba15f7a94bf_game_1", "B", 55),
    "o1_tjorn_A": ("35213180-28e4-4d14-bc18-a3491b0caccc_game_3", "A", 59),
    "o1_tjorn_B": ("2991586a-2549-4941-b1d7-5f70d369bb7b_game_1", "B", 58),
    "pantheon_tjorn_A": ("f43b96eb-0328-4548-94d6-5a9a6bb07622_game_6", "A", 59),
    "fable_tjorn_A": ("ca6e028a-1b6f-4f76-b4d8-de69d8f3e440_game_4", "A", 59),
    "fable_tjorn_B": ("f465126e-cd90-481b-89c2-639c471965e0_game_5", "B", 58),
    "clankers_tjorn_A": ("20cebd2e-1084-4f05-8345-c72c5530c171_game_7", "A", 58),
    "clankers_tjorn_B": ("558aed11-7fb7-454b-8360-ebe6012d2822_game_3", "B", 60),
    "coreflood_tjorn_A": ("e02c68b0-2819-4719-a829-b3e99d54192e_game_2", "A", 57),
    "coreflood_tjorn_B": ("3a4404ec-94b4-4909-a1c9-40412a2df848_game_6", "B", 58),
    "merch_tjorn_A": ("70fe43ff-fafe-42b2-949b-04e0da17b260_game_3", "A", 58),
}
rep = sys.argv[1]
os.makedirs(os.path.join(HERE, "puppets"), exist_ok=True)
for slug, (g, seat, ver) in sorted(CELLS.items()):
    p = os.path.join(rep, g + ".replay26")
    sc = script(p, seat)
    sc.update({"team": slug.split("_")[0], "map": "tjorn", "seat": seat, "version": ver, "src": g[:8] + "_g" + g[-1]})
    z = gzip.compress(json.dumps(sc, separators=(",", ":")).encode(), 9, mtime=0)
    open(os.path.join(HERE, "puppets", slug + ".json.gz"), "wb").write(z)
    e, res = endnums(p)
    th = "B" if seat == "A" else "A"
    print("%s v%d %s %s r%d | us %s | them %s | bots=%d %dKB" % (slug, ver, sc["src"], res["win_condition"], res["turns"],
                                                                 e[seat], e[th], len(sc["bots"]), len(z) // 1024))
