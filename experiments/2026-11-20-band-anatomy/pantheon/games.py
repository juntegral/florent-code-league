#!/usr/bin/env python3
"""List the v4d (our_version 5) games vs Pantheon: band rows of ops/challenges.jsonl + ladder rows of ops/results.jsonl.
Guards: set == band only; ladder rows only with our_version 5; skip sealed maps."""
import json, os, sys
ROOT = "/home/user/florent-code-league"
PID = "0bf8b248-8275-47c7-a4c3-4dd62ce8e93e"
US = "58d68446-8985-42f0-bf52-362e697f0fbb"
SEALED = {"sognefjord", "aland", "andoya", "gotland", "varanger"}
RDIR = "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/florent/replays"
ch = [json.loads(l) for l in open(f"{ROOT}/ops/challenges.jsonl") if l.strip()]
band = [r for r in ch if r.get("set") == "band" and r.get("team_id") == PID and r.get("our_version_at_send") == 5]
res = [json.loads(l) for l in open(f"{ROOT}/ops/results.jsonl") if l.strip()]
ladder = [r for r in res if r["kind"] == "ladder" and r["opponent"]["team_id"] == PID]
out = []
for r in band:
    info = json.load(open(f"{ROOT}/ops/cache/match_info/{r['match_id']}.json"))
    m = info["match"]
    assert m["teamAVersion"] == 5 or m["teamBVersion"] == 5
    seat = "A" if m["teamAId"] == US else "B"
    for g in info["games"]:
        if g["mapName"] in SEALED: continue
        out.append(dict(src="band", match_id=r["match_id"], game=g["gameNumber"], map=g["mapName"], seed=g["mapSeed"],
                        seat=seat, rounds=g["turnsPlayed"], win_condition=g["winCondition"],
                        we_won=(g["winnerId"] == US), turrets_us=g["turretsA" if seat == "A" else "turretsB"],
                        turrets_them=g["turretsB" if seat == "A" else "turretsA"],
                        replay=f"{RDIR}/{r['match_id']}_game_{g['gameNumber']}.replay26"))
print(f"# band rows (v5): {len(band)}; ladder rows vs Pantheon: {len(ladder)} with our_version "
      f"{[r['our_version'] for r in ladder]} -> v5 ladder rows: {sum(r['our_version']==5 for r in ladder)}", file=sys.stderr)
for g in out: g["replay_exists"] = os.path.exists(g["replay"])
json.dump(out, open("games.json", "w"), indent=1)
for g in out: print(g["match_id"][:8], g["game"], g["map"], g["seat"], g["rounds"], g["win_condition"], "WIN" if g["we_won"] else "loss", g["turrets_us"], g["turrets_them"], g["replay_exists"])
print(f"games {len(out)} wins {sum(g['we_won'] for g in out)} losses {sum(not g['we_won'] for g in out)}")
