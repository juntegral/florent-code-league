"""Inventory of server games where one of the six top teams plays, on all 15 rotation maps.
Reads ops/cache/match_info (never printed). Writes games.json: one row per (game, top-team side)."""
import glob, json, os, collections
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUR = json.load(open(os.path.join(ROOT, "ops/config.json")))["our_team_id"]
CACHES = glob.glob("/tmp/claude-0/*/*/scratchpad/florent/replays")
have = {}
for d in CACHES:
    for f in os.listdir(d):
        p = os.path.join(d, f)
        if f.endswith(".replay26") and os.path.getsize(p) > 0:
            have.setdefault(f, p)
TOP = {"TF": "TF", "Clankers": "Clankers", "Pantheon": "Pantheon", "Merch Trader": "Merch", "Fable Maximus": "Fable", "O(1)": "O1"}
rows = []; seen = set()
for f in sorted(glob.glob(os.path.join(ROOT, "ops/cache/match_info/*.json"))):
    d = json.load(open(f)); m = d["match"]
    for g in d["games"]:
        fn = "%s_game_%s.replay26" % (m["id"], g["gameNumber"])
        for side, other in (("A", "B"), ("B", "A")):
            nm = m["team%sName" % side]
            if nm not in TOP or (fn, side) in seen:
                continue
            seen.add((fn, side))
            rows.append(dict(gid=fn[:-9], mid=m["id"], n=g["gameNumber"], map=g["mapName"], done=m.get("completedAt"),
                             side=side, team=TOP[nm], ver=m.get("team%sVersion" % side), opp=m["team%sName" % other],
                             opp_us=m["team%sId" % other] == OUR, won=g["winnerSide"] == side.lower(),
                             wc=g["winCondition"], turns=g["turnsPlayed"], path=have.get(fn)))
json.dump(rows, open(os.path.join(HERE, "games.json"), "w"))
c = collections.Counter((r["team"], r["path"] is not None) for r in rows)
for k in sorted(c): print(k, c[k])
cm = collections.Counter((r["map"], r["team"]) for r in rows if r["path"])
ca = collections.Counter((r["map"], r["team"]) for r in rows)
maps = sorted({r["map"] for r in rows})
teams = sorted(TOP.values())
print("cached/all".ljust(12), " ".join(t.rjust(9) for t in teams))
for mp in maps:
    print(mp.ljust(12), " ".join(("%d/%d" % (cm[(mp, t)], ca[(mp, t)])).rjust(9) for t in teams))
