#!/usr/bin/env python3
"""List the v4d (our_version 5) games vs Big O: band rows of ops/challenges.jsonl + ladder rows of ops/results.jsonl.
Guards: set == band only; ladder rows only with our_version 5; skip sealed maps (Big O is not a top-five team, so inari/samso are allowed)."""
import json, os, sys
ROOT = "/home/user/florent-code-league"
OID = "f3362833-2d7a-4636-9a3c-e4f10fcebdc1"
US = "58d68446-8985-42f0-bf52-362e697f0fbb"
SEALED = {"sognefjord", "aland", "andoya", "gotland", "varanger"}
RDIR = "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/florent/replays"
ch = [json.loads(l) for l in open(f"{ROOT}/ops/challenges.jsonl") if l.strip()]
band = [r for r in ch if r.get("set") == "band" and r.get("team_id") == OID and r.get("our_version_at_send") == 5]
res = [json.loads(l) for l in open(f"{ROOT}/ops/results.jsonl") if l.strip()]
ladder = [r for r in res if r["kind"] == "ladder" and r["opponent"]["team_id"] == OID]
lad5 = [r for r in ladder if r["our_version"] == 5]
out = []
for src, mid in [("band", r["match_id"]) for r in band] + [("ladder", r["match_id"]) for r in lad5]:
    info = json.load(open(f"{ROOT}/ops/cache/match_info/{mid}.json"))
    m = info["match"]
    seat = "A" if m["teamAId"] == US else "B"
    assert (m["teamAId"] if seat == "B" else m["teamBId"]) == OID
    v = m["teamAVersion"] if seat == "A" else m["teamBVersion"]
    assert v in (5, None), v
    for g in info["games"]:
        if g["mapName"] in SEALED: continue
        out.append(dict(src=src, match_id=mid, game=g["gameNumber"], map=g["mapName"], seed=g["mapSeed"],
                        seat=seat, rounds=g["turnsPlayed"], win_condition=g["winCondition"],
                        we_won=(g["winnerId"] == US), turrets_us=g["turretsA" if seat == "A" else "turretsB"],
                        turrets_them=g["turretsB" if seat == "A" else "turretsA"],
                        replay=f"{RDIR}/{mid}_game_{g['gameNumber']}.replay26"))
print(f"# band rows (v5): {len(band)}; ladder rows vs Big O: {len(ladder)} with our_version "
      f"{[r['our_version'] for r in ladder]} -> v5 ladder rows: {len(lad5)}")
for g in out: g["replay_exists"] = os.path.exists(g["replay"])
json.dump(out, open("games.json", "w"), indent=1)
for g in out: print(g["src"], g["match_id"][:8], g["game"], g["map"], g["seat"], g["rounds"], g["win_condition"], "WIN" if g["we_won"] else "loss", g["turrets_us"], g["turrets_them"], g["replay_exists"])
print(f"games {len(out)} wins {sum(g['we_won'] for g in out)} losses {sum(not g['we_won'] for g in out)}")
