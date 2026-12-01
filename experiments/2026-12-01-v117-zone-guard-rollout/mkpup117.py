"""v117 Clankers puppets from the newest server losses on dovre (server v77-v80, Ti races), tjorn seat B (v79-v80) and samso seat B (v78-v79), scripted
with the gauntlet's mkpup_new.script (as v107 mkpup107.py). The puppet is the enemy's side of that game.
Writes puppets/<slug>.json.gz here (slug has no underscore in the team part).
  python3 -I experiments/2026-12-01-v117-zone-guard-rollout/mkpup117.py REPLAYDIR [REPLAYDIR ...]"""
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

# slug -> (game id, our seat, server version); ops/scoreboard_rows.jsonl, newest Clankers losses per cell.
CELLS = {
    "clk80_dovre_B": ("58cae630-0357-4d60-92b2-f951414fc5d7_game_7", "B", 80),
    "clk79_dovre_B": ("15479002-bf49-470e-*_game_5", "B", 79),
    "clk78_dovre_A": ("65f87ae0-15d0-4081-9372-e0948c7b0336_game_1", "A", 78),
    "clk78b_dovre_A": ("6f866e8f-b3a2-496f-*_game_3", "A", 78),
    "clk80_tjorn_B": ("58cae630-0357-4d60-92b2-f951414fc5d7_game_3", "B", 80),
    "clk79_tjorn_B": ("15479002-bf49-470e-*_game_1", "B", 79),
    "clk79_samso_B": ("15479002-bf49-470e-*_game_6", "B", 79),
    "clk78_samso_B": ("2f87da7b-22be-49d4-ad56-0f9ac081b0b0_game_2", "B", 78),
    "clk78b_samso_B": ("18d441b7-beff-44fc-*_game_4", "B", 78),
}


def find(g, dirs):
    pre, suf = (g.split("*") + [""])[:2] if "*" in g else (g, "")
    for d in dirs:
        for f in sorted(os.listdir(d)):
            if f.endswith(".replay26") and f.startswith(pre) and f[:-9].endswith(suf):
                if "*" in g or f == g + ".replay26":
                    return os.path.join(d, f)
    return None


def main():
    dirs = sys.argv[1:]
    os.makedirs(os.path.join(HERE, "puppets"), exist_ok=True)
    for slug, (g, seat, ver) in sorted(CELLS.items()):
        p = find(g, dirs)
        if p is None:
            print(slug, "no replay", g)
            continue
        sc = script(p, seat)
        gid = os.path.basename(p)[:-9]
        sc.update({"team": slug.split("_")[0], "map": slug.split("_")[1], "seat": seat, "version": ver,
                   "src": gid[:8] + "_g" + gid[-1]})
        z = gzip.compress(json.dumps(sc, separators=(",", ":")).encode(), 9, mtime=0)
        open(os.path.join(HERE, "puppets", slug + ".json.gz"), "wb").write(z)
        e, res = endnums(p)
        th = "B" if seat == "A" else "A"
        print("%s v%d %s %s r%d | us %s | them %s | bots=%d %dKB" % (slug, ver, sc["src"], res["win_condition"], res["turns"],
                                                                     e[seat], e[th], len(sc["bots"]), len(z) // 1024))


if __name__ == "__main__":
    main()
