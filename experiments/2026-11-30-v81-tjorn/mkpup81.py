"""v81 tjorn puppets from the three server v61 tjorn seat-A losses (Clankers, Coreflood, Merch: r1000 Ti races where enemy
spikes blocked our scripted opening r14-65). Same method as experiments/2026-11-30-v80-tjorn/mkpup80.py (the gauntlet's
mkpup_new.script). Writes puppets/<team>61_tjorn_A.json.gz here.
  python3 -I experiments/2026-11-30-v81-tjorn/mkpup81.py REPLAYDIR"""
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
CELLS = {
    "clankers61_tjorn_A": ("520111ec-07f2-4f36-a2d3-641cb3487a60_game_7", "A", 61),
    "coreflood61_tjorn_A": ("7cbefafc-35f3-45c9-9572-cd58b1fe789c_game_1", "A", 61),
    "merch61_tjorn_A": ("eeacdb3d-9e06-4b66-aa79-9bb6543def27_game_5", "A", 61),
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
