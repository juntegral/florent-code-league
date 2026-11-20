#!/usr/bin/env python3
"""Select every v4d (our_version 5) game against The Flotte Experience that this dissection may use.
Sources: ops/challenges.jsonl rows of set "band" (match info in ops/cache/match_info/<id>.json) and ladder rows of
ops/results.jsonl against the team. Excluded: sealed maps, any set other than band, other versions."""
import json, os, sys
ROOT = "/home/user/florent-code-league"
TEAM = "78b72cb2-22c7-4e17-bd36-2883eb5a8524"
US = "58d68446-8985-42f0-bf52-362e697f0fbb"
SEALED = {"sognefjord", "aland", "andoya", "gotland", "varanger"}
REPLAYS = "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/florent/replays"
games, skipped = [], []
for l in open(os.path.join(ROOT, "ops/challenges.jsonl")):
    r = json.loads(l)
    if r.get("set") != "band" or r.get("team_id") != TEAM or r.get("our_version_at_send") != 5:
        continue
    mi = json.load(open(os.path.join(ROOT, "ops/cache/match_info", r["match_id"] + ".json")))
    m = mi["match"]
    seat = "A" if m["teamAId"] == US else "B"
    for g in mi["games"]:
        if g["mapName"] in SEALED:
            skipped.append([r["match_id"], g["gameNumber"], g["mapName"], "sealed"]); continue
        games.append({"src": "band", "match_id": r["match_id"], "n": g["gameNumber"], "map": g["mapName"], "us": seat,
                      "rounds": g["turnsPlayed"], "win_condition": g["winCondition"], "won": g["winnerId"] == US,
                      "turrets_us": g["turrets" + seat], "turrets_them": g["turrets" + ("B" if seat == "A" else "A")],
                      "replay": os.path.join(REPLAYS, "%s_game_%d.replay26" % (r["match_id"], g["gameNumber"]))})
for l in open(os.path.join(ROOT, "ops/results.jsonl")):
    r = json.loads(l)
    if r.get("kind") != "ladder" or r.get("opponent", {}).get("team_id") != TEAM or r.get("our_version") != 5:
        continue
    for g in r["games"]:
        if g["map"] in SEALED:
            skipped.append([r["match_id"], g["n"], g["map"], "sealed"]); continue
        seat = g["our_side"]
        games.append({"src": "ladder", "match_id": r["match_id"], "n": g["n"], "map": g["map"], "us": seat,
                      "rounds": g["rounds"], "win_condition": g["win_condition"], "won": g["we_won"],
                      "turrets_us": g["turrets_" + seat.lower()], "turrets_them": g["turrets_" + ("b" if seat == "A" else "a")],
                      "replay": os.path.join(REPLAYS, "%s_game_%d.replay26" % (r["match_id"], g["n"]))})
for g in games:
    g["id"] = "%s-g%d-%s" % (g["match_id"][:8], g["n"], g["map"])
    g["replay_present"] = os.path.exists(g["replay"])
json.dump({"games": games, "skipped": skipped}, open(sys.argv[1], "w"), indent=1)
w = sum(g["won"] for g in games)
print("games", len(games), "won", w, "lost", len(games) - w, "skipped", skipped)
for g in games:
    print(g["id"], g["src"], "us=" + g["us"], g["rounds"], g["win_condition"], "W" if g["won"] else "L", "us", g["turrets_us"], "them", g["turrets_them"], "replay" if g["replay_present"] else "NO-REPLAY")
