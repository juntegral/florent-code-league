"""Who has the best economy on the pure-economy maps (inari, varanger): titanium collected at fixed rounds, per team,
from top-vs-top replays (launch_study/rep + one.jsonl game rows).  python3 -I econ_compare.py STUDY_DIR [maps...]"""
import json, os, sys, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../tools/replay"))
from render import Game  # noqa: E402
d = sys.argv[1]; maps = set(sys.argv[2:] or ["inari", "varanger"])
games = {}
for fn in os.listdir(os.path.join(d, "info")):
    j = json.load(open(os.path.join(d, "info", fn))); m = j.get("match", j)
    for g in (m.get("games") or j.get("games") or []):
        if g.get("mapName") in maps:
            games[(m["id"], g["gameNumber"])] = {"map": g["mapName"], "teams": {"A": m["teamAName"], "B": m["teamBName"]},
                                                  "winner": g.get("winnerSide", "").upper()}
RS = (100, 250, 500, 999)
rows = collections.defaultdict(list)
for (mid, g), r in sorted(games.items()):
    f = os.path.join(d, "rep", "%s_g%d.replay26" % (mid, g))
    if not os.path.exists(f):
        continue
    G = Game(f); n = len(G.d["rounds"])
    for side in "AB":
        other = "B" if side == "A" else "A"
        v = [G.d["rounds"][min(x, n - 1)][side]["titanium_collected"] for x in RS]
        o = [G.d["rounds"][min(x, n - 1)][other]["titanium_collected"] for x in RS]
        rows[r["teams"][side]].append((r["map"], r["teams"][other], v, o, n, r["winner"] == side))
print("team | games | Ti coll r100 / r250 / r500 / end (mean) | share of both teams' Ti at end | wins | n<1000")
for t, xs in sorted(rows.items(), key=lambda kv: -sum(x[2][3] for x in kv[1]) / len(kv[1])):
    k = len(xs); m = [sum(x[2][i] for x in xs) / k for i in range(4)]
    sh = sum(x[2][3] / max(1, x[2][3] + x[3][3]) for x in xs) / k
    print("%s | %d | %s | %.2f | %d | %d" % (t, k, " / ".join("%.0f" % v for v in m), sh, sum(x[5] for x in xs),
                                         sum(x[4] < 1000 for x in xs)))
