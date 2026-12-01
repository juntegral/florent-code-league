"""v83 puppets on varanger / inari / oresund (scripted with the gauntlet's mkpup.script via v77 mkpup_new, as
experiments/2026-11-30-v80-tjorn/mkpup80.py). Writes puppets/<team>_<map>_<our seat>.json.gz here:
  tf  = the NEW TF (our v60/v61 server losses by 10 Ti, docs/tf-regression-2026-12-01.md)
  tfo = the OLD TF (our v58/v59 server wins on tiebreaks)
  clankers / coreflood = the newest server game vs that team on the map and seat (ops/scoreboard_rows.jsonl, any result).
Reads no match_info.  python3 -I experiments/2026-12-01-v83-tf-races/mkpup83.py REPLAYDIR"""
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
from holdout import Holdout  # noqa: E402

MAPS = ("varanger", "inari", "oresund")
TF = {  # slug -> (match id prefix, game)
    "tf_varanger_A": ("6ae784ed", 6), "tf_varanger_B": ("8b0b3021", 5), "tf_inari_A": ("7214e11f", 4),
    "tf_inari_B": ("8b8d9e2a", 2), "tf_oresund_A": ("44d6c610", 2), "tf_oresund_B": ("1fb5195b", 2),
    "tfo_varanger_A": ("3e648d10", 1), "tfo_varanger_B": ("a9ae8a6e", 7), "tfo_inari_A": ("3e648d10", 4),
    "tfo_inari_B": ("a2098d16", 5), "tfo_oresund_A": ("3e648d10", 6), "tfo_oresund_B": ("a2098d16", 7),
}
rep = sys.argv[1]
rows = [json.loads(l) for l in open(os.path.join(ROOT, "ops", "scoreboard_rows.jsonl"))]
H = Holdout(ROOT)
cells = {}
for r in rows:
    if r.get("map") not in MAPS or not r.get("gid"):
        continue
    p = os.path.join(rep, "%s_game_%d.replay26" % (r["match_id"], r["game"]))
    if not os.path.exists(p):
        continue
    for slug, (mid, g) in TF.items():
        if r["match_id"].startswith(mid) and r["game"] == g:
            cells[slug] = (r, p)
    team = {"Clankers": "clankers", "Coreflood": "coreflood"}.get(r.get("opp"))
    if team and not H.why(r["match_id"], r["map"], r["opp_id"]):
        cells["%s_%s_%s" % (team, r["map"], r["seat"])] = (r, p)  # file order: the last row (newest) wins
os.makedirs(os.path.join(HERE, "puppets"), exist_ok=True)
for slug, (r, p) in sorted(cells.items()):
    seat = r["seat"]
    sc = script(p, seat)
    sc.update({"team": slug.split("_")[0], "map": r["map"], "seat": seat, "version": r["ver"],
               "src": "%s_g%d" % (r["match_id"][:8], r["game"])})
    z = gzip.compress(json.dumps(sc, separators=(",", ":")).encode(), 9, mtime=0)
    open(os.path.join(HERE, "puppets", slug + ".json.gz"), "wb").write(z)
    e, res = endnums(p)
    th = "B" if seat == "A" else "A"
    print("%s v%d %s %s %s r%d | us %s | them %s | bots=%d %dKB" % (
        slug, r["ver"], sc["src"], "W" if r["result"] == 1 else "L", res["win_condition"], res["turns"], e[seat], e[th],
        len(sc["bots"]), len(z) // 1024))
