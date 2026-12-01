"""v98 sognefjord Clankers puppets (the gauntlet's mkpup_new.script, as v87's mkpup87.py):
- our latest server sognefjord losses to Clankers (v67-v71), and
- Clankers' side of two games O(1) won (48a73b2b g1 O(1) seat A, 0c420e6e g5 O(1) seat B): "what Clankers did against
  a defence that held" (puppet seat = O(1)'s seat).
Writes puppets/<slug>_sognefjord_<seat>.json.gz here.
  python3 -I experiments/2026-12-01-v98-others-defence/mkpup98.py REPLAYDIR [REPLAYDIR ...]"""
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
    "clk71b_sognefjord_B": ("fb39a75e-2548-4891-8cc4-dab6a2a78bc3_game_2", "B", 71),
    "clk70b_sognefjord_B": ("50ea09c3-5227-4013-be35-4db29f55ce55_game_4", "B", 70),
    "clk69b_sognefjord_B": ("5fae7dea-4064-44c8-8336-c1f14f2abebb_game_7", "B", 69),
    "clk67a_sognefjord_A": ("dbf31a7a-0db1-4273-8a3e-cbc5b471da0a_game_1", "A", 67),
    "clk67c_sognefjord_A": ("2f4f0745-3059-4338-ade4-a98f398bb4f4_game_7", "A", 67),
    "clko1a_sognefjord_A": ("48a73b2b-0239-4282-817c-55b81b19f58c_game_1", "A", 0),
    "clko1b_sognefjord_B": ("0c420e6e-" + "*", "B", 0),
}


def find(g, dirs):
    for d in dirs:
        for f in sorted(os.listdir(d)):
            if f.endswith(".replay26") and (f == g + ".replay26" or (g.endswith("*") and f.startswith(g[:-1]) and f.endswith("_game_5.replay26"))):
                return os.path.join(d, f)
    return None


dirs = sys.argv[1:]
os.makedirs(os.path.join(HERE, "puppets"), exist_ok=True)
for slug, (g, seat, ver) in sorted(CELLS.items()):
    p = find(g, dirs)
    if p is None:
        print(slug, "replay missing")
        continue
    sc = script(p, seat)
    sc.update({"team": slug.split("_")[0], "map": "sognefjord", "seat": seat, "version": ver, "src": os.path.basename(p)[:8] + "_g" + p[-10]})
    z = gzip.compress(json.dumps(sc, separators=(",", ":")).encode(), 9, mtime=0)
    open(os.path.join(HERE, "puppets", slug + ".json.gz"), "wb").write(z)
    e, res = endnums(p)
    th = "B" if seat == "A" else "A"
    print("%s v%d %s %s r%d | us %s | them %s | bots=%d %dKB" % (slug, ver, sc["src"], res["win_condition"], res["turns"],
                                                                 e[seat], e[th], len(sc["bots"]), len(z) // 1024))
