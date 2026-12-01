"""v115 puppets: TF lofoten / aland server games (server version >= 60, loss.py), scripted with the gauntlet's
mkpup_new.script (as experiments/2026-12-01-v88-hallands-b/mkpup88.py). Slug has no underscore (gauntlet run.py splits).
Writes puppets/<slug>_<map>_<seat>.json.gz here.   python3 -I mkpup97.py REPLAYDIR"""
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

# slug_map_seat -> (game file stem, server version). Newest loss per (team, map, our seat), loss.py summaries.
CELLS = {
    "tf69_lofoten_A": ("ad1e1519-*_game_6", 69),
    "tf69_lofoten_B": ("df0aa6d7-*_game_5", 69),
}
CELLS97 = {
    # senja A: TF r156-164 core kill (16/16 the same game), Coreflood Ti 10/10, Clankers Ti
    "tf68_senja_A": ("69a51c58-*_game_4", 68),
    "cfd61_senja_A": ("1593d5eb-*_game_5", 61),
    "clk68_senja_A": ("72ca7c3f-*_game_3", 68),
    # senja B: TF thrown sentinels (r138-541), Clankers Ti, Coreflood Ti
    "tf69_senja_B": ("6d8434ce-*_game_7", 69),
    "tf68_senja_B": ("0f9416aa-*_game_2", 68),
    "clk69_senja_B": ("c5cc7c50-*_game_1", 69),
    "cfd61_senja_B": ("8eb46c9f-*_game_5", 61),
    # aland A: Clankers / Merch / Fable / TF
    "clk67_aland_A": ("dbf31a7a-*_game_2", 67),
    "clk61_aland_A": ("6acca215-*_game_1", 61),
    "mer61_aland_A": ("0119ceb2-*_game_6", 61),
    "fab69_aland_A": ("9b180a0a-*_game_6", 69),
    "tf69_aland_A": ("ad1e1519-*_game_2", 69),
    # aland B: TF core kill r500-532, Clankers, Pantheon, Cookie
    "tf69_aland_B": ("df0aa6d7-*_game_1", 69),
    "clk67_aland_B": ("0ae3c9bb-*_game_7", 67),
    "pan69_aland_B": ("6f255f50-*_game_5", 69),
    "cse67_aland_B": ("eae4dae9-*_game_4", 67),
}
if __name__ == "__main__":
    import glob
    rep = sys.argv[1]
    only = sys.argv[2:]
    os.makedirs(os.path.join(HERE, "puppets"), exist_ok=True)
    for slug, (g, ver) in sorted(CELLS.items()):
        if only and slug not in only:
            continue
        p = glob.glob(os.path.join(rep, g + ".replay26"))[0]
        team, m, seat = slug.split("_")
        sc = script(p, seat)
        sc.update({"team": team, "map": m, "seat": seat, "version": ver, "src": os.path.basename(p)[:8] + "_g" + p[-10]})
        z = gzip.compress(json.dumps(sc, separators=(",", ":")).encode(), 9, mtime=0)
        open(os.path.join(HERE, "puppets", slug + ".json.gz"), "wb").write(z)
        e, res = endnums(p)
        th = "B" if seat == "A" else "A"
        print("%s v%d %s %s r%d | us %s | them %s | bots=%d %dKB" % (slug, ver, sc["src"], res["win_condition"], res["turns"],
                                                                     e[seat], e[th], len(sc["bots"]), len(z) // 1024))
