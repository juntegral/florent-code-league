"""v90 puppets: the NEWEST TF (server v64-v69 games, 12-01 02:50Z on) on inari / varanger, both our seats, built with the
gauntlet's mkpup.script (via v77 mkpup_new) as experiments/2026-12-01-v83-tf-races/mkpup83.py.
Writes puppets/tfn_<map>_<our seat>.json.gz here.  Reads no match_info (games are named by id prefix below).
  python3 -I experiments/2026-12-01-v90-tf-inari-varanger/mkpup90.py REPLAYDIR"""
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
# slug -> (match id prefix, game, our seat, our server version); every v64-v69 TF game on these maps ends the same
GAMES = {
    "tfn_varanger_A": ("a6cfad9f", 1, "A", 65), "tfn_varanger_B": ("e3c740a9", 2, "B", 65),
    "tfn_inari_A": ("a6cfad9f", 4, "A", 65), "tfn_inari_B": ("e3c740a9", 5, "B", 65),
}
rep = sys.argv[1]
os.makedirs(os.path.join(HERE, "puppets"), exist_ok=True)
for slug, (mid, g, seat, ver) in sorted(GAMES.items()):
    p = [os.path.join(rep, f) for f in os.listdir(rep) if f.startswith(mid) and f.endswith("_game_%d.replay26" % g)][0]
    sc = script(p, seat)
    m = slug.split("_")[1]
    sc.update({"team": "tfn", "map": m, "seat": seat, "version": ver, "src": "%s_g%d" % (mid, g)})
    z = gzip.compress(json.dumps(sc, separators=(",", ":")).encode(), 9, mtime=0)
    open(os.path.join(HERE, "puppets", slug + ".json.gz"), "wb").write(z)
    e, res = endnums(p)
    th = "B" if seat == "A" else "A"
    print("%s v%d %s %s r%d | us %s | them %s | bots=%d %dKB" % (
        slug, ver, sc["src"], res["win_condition"], res["turns"], e[seat], e[th], len(sc["bots"]), len(z) // 1024))
