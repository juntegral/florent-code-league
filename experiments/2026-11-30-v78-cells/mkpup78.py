"""v78 puppets: per (team, map, our seat) the newest non-held-out server game with a replay completed >= SINCE, scripted
with the gauntlet's mkpup.script (as experiments/2026-11-30-v77-newtf/mkpup_new.py, any team). match_info is used only
for completedAt (never printed). Writes puppets/<team>_<map>_<seat>.json.gz here (team key lower-case, as the gauntlet).
  python3 -I experiments/2026-11-30-v78-cells/mkpup78.py TEAM MAP[,MAP] [--since 2026-11-29T22:58] [--list] [--seats A B]"""
import argparse, gzip, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
NT = os.path.join(ROOT, "experiments", "2026-11-30-v77-newtf")
sys.path.insert(0, NT)
sys.path.insert(0, ROOT + "/tools/replay")
import newtf_games  # noqa: E402
from holdout import Holdout  # noqa: E402

src = open(os.path.join(NT, "mkpup_new.py")).read()
src = src[:src.index("\ndef main()")]
G = {"__file__": os.path.join(NT, "mkpup_new.py"), "__name__": "mkpup_new"}
exec(compile(src, "mkpup_new.py", "exec"), G)
script, endnums = G["script"], G["endnums"]

ap = argparse.ArgumentParser()
ap.add_argument("team")
ap.add_argument("maps")
ap.add_argument("--since", default="2026-11-29T22:58")
ap.add_argument("--list", action="store_true")
ap.add_argument("--seats", nargs="*", default=["A", "B"])
a = ap.parse_args()
maps = a.maps.split(",")
W = newtf_games.when()
H = Holdout(ROOT)
rows = []
for r in map(json.loads, open(ROOT + "/ops/scoreboard_rows.jsonl")):
    if r.get("opp") != a.team or r.get("map") not in maps or not r.get("gid"):
        continue
    t = W.get(r["match_id"], "")
    p = os.path.join(newtf_games.REP, "%s_game_%d.replay26" % (r["match_id"], r["game"]))
    rows.append(dict(r, t=t, rep=p if os.path.exists(p) else None, hold=bool(H.why(r["match_id"], r["map"], r["opp_id"]))))
rows.sort(key=lambda r: (r["map"], r["seat"], r["t"]))
pick = {}
for r in rows:
    new = r["t"] >= a.since
    if a.list:
        print(r["map"], r["seat"], r["t"][5:16], "v%d" % r["ver"], "W" if r["result"] == 1 else "L", r["cond"],
              r["rounds"], r["match_id"][:8] + "_g%d" % r["game"], "rep" if r["rep"] else "-",
              "HOLD" if r["hold"] else "", "new" if new else "")
    if new and r["rep"] and not r["hold"] and r["seat"] in a.seats:
        pick[(r["map"], r["seat"])] = r
if a.list:
    sys.exit(0)
os.makedirs(os.path.join(HERE, "puppets"), exist_ok=True)
for (m, seat), r in sorted(pick.items()):
    sc = script(r["rep"], seat)
    sc.update({"team": a.team, "map": m, "seat": seat, "version": r["ver"], "src": "%s_g%d" % (r["match_id"][:8], r["game"])})
    z = gzip.compress(json.dumps(sc, separators=(",", ":")).encode(), 9, mtime=0)
    slug = "%s_%s_%s" % (a.team.lower(), m, seat)
    open(os.path.join(HERE, "puppets", slug + ".json.gz"), "wb").write(z)
    e, res = endnums(r["rep"])
    th = "B" if seat == "A" else "A"
    print("%s v%d %s %s %s r%d | us coll/stored/harv %s | them %s | bots=%d %dKB" % (
        slug, r["ver"], sc["src"], "W" if r["result"] == 1 else "L", res["win_condition"], res["turns"],
        e[seat], e[th], len(sc["bots"]), len(z) // 1024))
