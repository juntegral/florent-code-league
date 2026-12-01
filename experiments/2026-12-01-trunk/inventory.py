"""Inventory: server games on sognefjord/gotland/hallands/heimaey/fano where a winner team (O(1), we eat rocks,
Merch Trader, Clankers) plays, plus our games vs those teams. Reads ops/cache/match_info inside (never printed).
Writes games.json (no raw match_info). python3 -I inventory.py"""
import glob, json, os, collections
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
MAPS = ("sognefjord", "gotland", "hallands", "heimaey", "fano")
WIN = {"O(1)", "we eat rocks", "Merch Trader", "Clankers"}
OUR = json.load(open(os.path.join(ROOT, "ops/config.json")))["our_team_id"]
MI = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(ROOT))), "ops/cache/match_info") \
    if not os.path.isdir(os.path.join(ROOT, "ops/cache/match_info")) else os.path.join(ROOT, "ops/cache/match_info")
CACHES = glob.glob("/tmp/claude-0/*/*/scratchpad/florent/replays") + [os.path.join(HERE, "_replays")]
have = {}
for d in CACHES:
    if not os.path.isdir(d):
        continue
    for f in os.listdir(d):
        if f.endswith(".replay26") and os.path.getsize(os.path.join(d, f)) > 0:
            have.setdefault(f, os.path.join(d, f))
rows = []
for f in glob.glob(os.path.join(MI, "*.json")):
    try:
        d = json.load(open(f)); m = d["match"]
    except Exception:
        continue
    for g in d.get("games", []):
        if g.get("mapName") not in MAPS:
            continue
        A, B = (m["teamAName"], m["teamAId"], m.get("teamAVersion")), (m["teamBName"], m["teamBId"], m.get("teamBVersion"))
        names = {A[0], B[0]}
        if not (names & WIN):
            continue
        fn = "%s_game_%s.replay26" % (m["id"], g["gameNumber"])
        rows.append(dict(mid=m["id"], n=g["gameNumber"], map=g["mapName"], done=m.get("completedAt"), A=A[0], B=B[0],
                         Aus=A[1] == OUR, Bus=B[1] == OUR, Av=A[2], Bv=B[2], ws=g.get("winnerSide"),
                         wc=g.get("winCondition"), turns=g.get("turnsPlayed"), path=have.get(fn)))
json.dump(rows, open(os.path.join(HERE, "games.json"), "w"))
c = collections.Counter()
for r in rows:
    us = r["Aus"] or r["Bus"]
    if us:
        key = ("us-vs", r["B"] if r["Aus"] else r["A"], r["map"])
    else:
        key = ("other", "+".join(sorted(names_ & WIN)) if (names_ := {r["A"], r["B"]}) else "", r["map"])
    c[key + (r["path"] is not None,)] += 1
for k in sorted(c):
    print(k, c[k])
print(len(rows), "rows; have", sum(r["path"] is not None for r in rows))
