"""Pick top-team games against teams other than us: python3 -I others_pick.py SCRATCH_OTHERS_DIR
Reads SCRATCH/mi/*.json (`fcode match info --json` of recent non-us matches of the six top teams, kept in scratch, never
printed). Writes SCRATCH/rows.json (games.json-shaped rows, at most PER per (map, team), most recent first) and
SCRATCH/dl_todo.txt ("match_id game_number" lines to download). Prints counts only."""
import collections, glob, json, os, sys
D = sys.argv[1]
PER = 5
TOP = {"TF": "TF", "Clankers": "Clankers", "Pantheon": "Pantheon", "Merch Trader": "Merch", "Fable Maximus": "Fable", "O(1)": "O1"}
MAPS = {"aland", "andoya", "dovre", "fano", "gotland", "hallands", "heimaey", "lofoten", "samso", "senja", "sognefjord", "tjorn"}
rows, bad = [], 0
for f in glob.glob(os.path.join(D, "mi", "*.json")):
    try:
        d = json.load(open(f))
    except Exception:  # noqa: BLE001
        bad += 1; continue
    m = d["match"]
    for g in d["games"]:
        if g["mapName"] not in MAPS or not g.get("winnerSide"):
            continue
        fn = "%s_game_%s" % (m["id"], g["gameNumber"])
        for side, other in (("A", "B"), ("B", "A")):
            nm = m["team%sName" % side]
            if nm in TOP:
                rows.append(dict(gid=fn, mid=m["id"], n=g["gameNumber"], map=g["mapName"], done=m.get("completedAt"), side=side,
                                 team=TOP[nm], ver=m.get("team%sVersion" % side), opp=m["team%sName" % other], opp_us=False,
                                 won=g["winnerSide"] == side.lower(), wc=g["winCondition"], turns=g["turnsPlayed"], path=None))
rows.sort(key=lambda r: r["done"] or "", reverse=True)
c = collections.Counter(); gids = set()
for r in rows:
    k = (r["map"], r["team"])
    if c[k] < PER:
        c[k] += 1; gids.add(r["gid"])
allp = [r for r in rows if r["gid"] in gids]
json.dump(allp, open(os.path.join(D, "rows.json"), "w"))
open(os.path.join(D, "dl_todo.txt"), "w").write("\n".join(sorted({"%s %s" % (r["mid"], r["n"]) for r in allp})) + "\n")
print("bad", bad, "rows", len(rows), "games", len(gids), "picked rows", len(allp))
for t in TOP.values():
    print(t.ljust(9), " ".join("%s:%d" % (m[:4], c[(m, t)]) for m in sorted(MAPS)))
