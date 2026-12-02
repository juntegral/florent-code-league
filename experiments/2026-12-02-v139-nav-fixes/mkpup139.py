"""v139 puppet of the review game (docs/review-dovre-b-d85551c5-2026-12-02.md): Clankers' side of d85551c5 g6 (dovre, our
seat B, our server v92), scripted with mkpup120.py's script (the gauntlet's mkpup_new.script). clk85a = the same script
with "mineaware" (Clankers walked round our corridor mine at r214-216 in that game).
Writes puppets/<slug>.json.gz here.  python3 -I experiments/2026-12-02-v139-nav-fixes/mkpup139.py REPLAYDIR [...]"""
import gzip
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
P120 = os.path.join(ROOT, "experiments", "2026-12-01-v120-dovre-b-ore", "mkpup120.py")
src = open(P120).read()
src = src[:src.index("\ndef main()")]
G = {"__file__": P120, "__name__": "mkpup120"}
exec(compile(src, "mkpup120.py", "exec"), G)
script, endnums, find = G["script"], G["endnums"], G["find"]

CELLS = {
    "clk85_dovre_B": ("d85551c5-a9e4-4a3c-b9c4-dc42b3842d7b_game_6", "B", 92, False),
    "clk85a_dovre_B": ("d85551c5-a9e4-4a3c-b9c4-dc42b3842d7b_game_6", "B", 92, True),
}


def main():
    dirs = sys.argv[1:]
    os.makedirs(os.path.join(HERE, "puppets"), exist_ok=True)
    for slug, (g, seat, ver, aware) in sorted(CELLS.items()):
        p = find(g, dirs)
        if p is None:
            print(slug, "no replay", g)
            continue
        sc = script(p, seat)
        if aware:
            sc["mineaware"] = True
        sc.update({"team": slug.split("_")[0], "map": slug.split("_")[1], "seat": seat, "version": ver,
                   "src": g[:8] + "_g" + g[-1]})
        z = gzip.compress(json.dumps(sc, separators=(",", ":")).encode(), 9, mtime=0)
        open(os.path.join(HERE, "puppets", slug + ".json.gz"), "wb").write(z)
        e, res = endnums(p)
        th = "B" if seat == "A" else "A"
        print("%s v%d %s %s r%d | us %s | them %s | bots=%d %dKB" % (slug, ver, sc["src"], res["win_condition"], res["turns"],
                                                                     e[seat], e[th], len(sc["bots"]), len(z) // 1024))


if __name__ == "__main__":
    main()
