"""v88 hallands seat-B puppets from our server hallands seat-B losses v60-v63 (TF x2, Clankers x3, Merch x2, Coreflood,
Fable), scripted with the gauntlet's mkpup_new.script (as experiments/2026-12-01-v87-sognefjord-clankers/mkpup87.py).
Writes puppets/<slug>_hallands_B.json.gz here (slug has no underscore: gauntlet run.py splits on it).
  python3 -I experiments/2026-12-01-v88-hallands-b/mkpup88.py REPLAYDIR"""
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

# slug -> (game id, our seat, server version); hallands seat-B losses, ver >= 60, ops/scoreboard_rows.jsonl
# (the 11 TF v61-v63 r264 games are one game: same rounds, same first hit r81 — 6eb1edb4 stands for them)
CELLS = {
    "tf63_hallands_B": ("6eb1edb4-c5fd-413a-a20e-2e3187f91e7d_game_6", "B", 63),
    "tf61_hallands_B": ("57e575e1-40cc-421c-91e3-783c6522990c_game_5", "B", 61),
    "clk60_hallands_B": ("558aed11-7fb7-454b-8360-ebe6012d2822_game_2", "B", 60),
    "clk61_hallands_B": ("4d0d85dc-7a9c-408d-bdf1-a6ae2ea56725_game_6", "B", 61),
    "clk62_hallands_B": ("335d8000-0e1c-4b66-b57a-ff643dc93051_game_3", "B", 62),
    "mer61_hallands_B": ("35eb7e0a-bd85-4670-a57e-2fe52ebd6a20_game_4", "B", 61),
    "mer61k_hallands_B": ("a3025e1b-7e8d-42e9-8da2-fd04a67a310e_game_2", "B", 61),
    "cfd61_hallands_B": ("760cb2d6-e0c7-483e-b81b-4d2123ff9caa_game_7", "B", 61),
    "fab61_hallands_B": ("3118cb40-dd02-4e6b-b20e-1ba8ddff2b7c_game_2", "B", 61),
}
rep = sys.argv[1]
os.makedirs(os.path.join(HERE, "puppets"), exist_ok=True)
for slug, (g, seat, ver) in sorted(CELLS.items()):
    p = os.path.join(rep, g + ".replay26")
    sc = script(p, seat)
    sc.update({"team": slug.split("_")[0], "map": "hallands", "seat": seat, "version": ver, "src": g[:8] + "_g" + g[-1]})
    z = gzip.compress(json.dumps(sc, separators=(",", ":")).encode(), 9, mtime=0)
    open(os.path.join(HERE, "puppets", slug + ".json.gz"), "wb").write(z)
    e, res = endnums(p)
    th = "B" if seat == "A" else "A"
    print("%s v%d %s %s r%d | us %s | them %s | bots=%d %dKB" % (slug, ver, sc["src"], res["win_condition"], res["turns"],
                                                                 e[seat], e[th], len(sc["bots"]), len(z) // 1024))
