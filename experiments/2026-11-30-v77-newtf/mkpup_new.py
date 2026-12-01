"""New-TF puppets: per (map, our seat) the newest server game vs TF completed >= 2026-11-29T22:58 UTC (newtf_games.py),
scripted with the gauntlet's mkpup.script (any result). Writes puppets/tf_<map>_<seat>.json.gz here and prints the
server end numbers (Ti collected, stored, live harvesters by kind count from the decoded last round).
  python3 -I experiments/2026-11-30-v77-newtf/mkpup_new.py [--maps M ...]"""
import argparse, gzip, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT + "/tools/replay")
import decode  # noqa: E402
import newtf_games  # noqa: E402

src = open(os.path.join(ROOT, "experiments", "2026-11-30-gauntlet", "mkpup.py")).read()
src = src[:src.rindex("\nmain()")]
G = {"__file__": os.path.join(ROOT, "experiments", "2026-11-30-gauntlet", "mkpup.py"), "__name__": "mkpup"}
exec(compile(src, "mkpup.py", "exec"), G)
script = G["script"]


def endnums(path):
    d = decode.decode(path, with_entities=True)
    res = d["result"]
    life = d["lifetimes"]
    life = life.values() if isinstance(life, dict) else life
    T = res["turns"]
    h = {t: sum(1 for L in life if L["team"] == t and L["kind"] == "harvester" and (L["died"] is None or L["died"] > T))
         for t in "AB"}
    return {t: (res["%s_titanium_collected" % t.lower()], res.get("%s_titanium" % t.lower()), h[t]) for t in "AB"}, res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--maps", nargs="*")
    a = ap.parse_args()
    pick = {}
    for r in newtf_games.games():
        if r["rep"] and not r["hold"] and (not a.maps or r["map"] in a.maps):
            pick[(r["map"], r["seat"])] = r  # sorted by time: the newest wins
    os.makedirs(os.path.join(HERE, "puppets"), exist_ok=True)
    for (m, seat), r in sorted(pick.items()):
        sc = script(r["rep"], seat)
        sc.update({"team": "TF", "map": m, "seat": seat, "version": r["ver"], "src": "%s_g%d" % (r["match_id"][:8], r["game"])})
        z = gzip.compress(json.dumps(sc, separators=(",", ":")).encode(), 9, mtime=0)
        open(os.path.join(HERE, "puppets", "tf_%s_%s.json.gz" % (m, seat)), "wb").write(z)
        e, res = endnums(r["rep"])
        th = "B" if seat == "A" else "A"
        print("tf_%s_%s v%d %s %s %s r%d | us coll/stored/harv %s | TF %s | bots=%d %dKB" % (
            m, seat, r["ver"], sc["src"], "W" if r["result"] == 1 else "L", res["win_condition"], res["turns"],
            e[seat], e[th], len(sc["bots"]), len(z) // 1024))


main()
