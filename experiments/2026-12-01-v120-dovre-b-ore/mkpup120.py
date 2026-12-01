"""v120 puppets for dovre seat B (docs/build-v120-dovre-b-ore-2026-12-01.md): the enemy's side of server games, scripted
with the gauntlet's mkpup_new.script (as mkpup117.py). Clankers: the newest seat-B losses since server v69 (each one the
r55 corridor raider + r72-103 spikes round my core). TF: one loss and one win of seat B since v69 (TF senses our hidden
mines on its next tile: "mineaware", as mkpup108.py).
Writes puppets/<slug>.json.gz here.
  python3 -I experiments/2026-12-01-v120-dovre-b-ore/mkpup120.py REPLAYDIR [REPLAYDIR ...]"""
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

# slug -> (game id, our seat, server version, mine-aware); ops/scoreboard_rows.jsonl.
CELLS = {
    "clk78c_dovre_B": ("2f87da7b-22be-49d4-ad56-0f9ac081b0b0_game_1", "B", 78, False),
    "clk78d_dovre_B": ("18d441b7-beff-44fc-9810-e5fb09aaca4a_game_3", "B", 78, False),
    "clk72_dovre_B": ("05c591b2-5580-4559-ae84-0e81fd5c24f9_game_5", "B", 72, False),
    "clk71_dovre_B": ("fb39a75e-2548-4891-8cc4-dab6a2a78bc3_game_7", "B", 71, False),
    "clk70_dovre_B": ("50ea09c3-5227-4013-be35-4db29f55ce55_game_1", "B", 70, False),
    "clk69_dovre_B": ("268cf7e9-2e35-4fb8-8610-79159ff5b2b4_game_5", "B", 69, False),
    "tf71_dovre_B": ("c632af82-dae4-4d41-b9d8-ed7cfc118d9f_game_6", "B", 71, True),
    "tf78_dovre_B": ("0a7ed489-806b-418a-9433-19115f08e0a2_game_4", "B", 78, True),
    "tf70_dovre_B": ("fe309192-1fdb-4c94-8aed-301dffd1bb3a_game_2", "B", 70, True),
}


def find(g, dirs):
    for d in dirs:
        p = os.path.join(d, g + ".replay26")
        if os.path.exists(p):
            return p
    return None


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
