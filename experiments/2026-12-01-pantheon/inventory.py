"""Inventory of server games on the six open maps that involve Pantheon, or us vs Merch/Fable/Clankers.
Reads ops/cache/match_info inside (never printed). Writes games.jsonl (one row per game, no raw match_info)."""
import glob, json, os, sys, collections
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OPEN = ("fano", "gotland", "hallands", "heimaey", "lofoten", "samso")
OUR = json.load(open(os.path.join(ROOT, "ops/config.json")))["our_team_id"]
CACHES = glob.glob("/tmp/claude-0/*/*/scratchpad/florent/replays") + glob.glob("/tmp/claude-0/*/scratchpad/florent/replays")
have = {}
for d in CACHES:
    for f in os.listdir(d):
        if f.endswith(".replay26") and os.path.getsize(os.path.join(d, f)) > 0:
            have.setdefault(f, os.path.join(d, f))
TOP = {"Pantheon", "Merch Trader", "Fable Maximus", "Clankers"}
rows = []
for f in glob.glob(os.path.join(ROOT, "ops/cache/match_info/*.json")):
    d = json.load(open(f)); m = d["match"]
    for g in d["games"]:
        if g["mapName"] not in OPEN: continue
        A, B = (m["teamAName"], m["teamAId"], m.get("teamAVersion")), (m["teamBName"], m["teamBId"], m.get("teamBVersion"))
        names = {A[0], B[0]}
        us = OUR in (A[1], B[1])
        if "Pantheon" in names or (us and names & TOP):
            fn = "%s_game_%s.replay26" % (m["id"], g["gameNumber"])
            rows.append(dict(mid=m["id"], n=g["gameNumber"], map=g["mapName"], done=m["completedAt"], A=A[0], B=B[0],
                             Aus=A[1] == OUR, Bus=B[1] == OUR, Av=A[2], Bv=B[2], ws=g["winnerSide"], wc=g["winCondition"],
                             turns=g["turnsPlayed"], path=have.get(fn)))
json.dump(rows, open("games.json", "w"))
c = collections.Counter()
for r in rows:
    us = r["Aus"] or r["Bus"]
    opp = r["B"] if r["Aus"] else r["A"] if r["Bus"] else ("Pantheon-vs-" + (r["B"] if r["A"] == "Pantheon" else r["A"]))
    key = ("us" if us else "other", opp if us else "Pantheon-vs-x", r["map"], r["path"] is not None)
    c[key] += 1
for k in sorted(c): print(k, c[k])
print(len(rows), "rows; missing", sum(r["path"] is None for r in rows))
