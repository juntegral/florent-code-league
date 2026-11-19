"""How repeatable are server pairs? v1 played top5 and mid4 twice on the same pinned opponent submissions and maps.
Usage: python3 -I experiments/2026-11-19-server-repeat/repeat.py"""
import json
OURS = "58d68446-8985-42f0-bf52-362e697f0fbb"
blocks = {}
for l in open("ops/challenges.jsonl"):
    r = json.loads(l)
    if r.get("our_version_at_send") != 1 or not r.get("match_id"):
        continue
    d = json.load(open("ops/cache/match_info/%s.json" % r["match_id"]))
    if d["match"]["status"] != "complete":
        continue
    sub = r.get("pin_match") or r["match_id"]
    for g in d["games"]:
        blocks.setdefault((r["team"], sub, g["mapName"]), []).append((g["winnerId"] == OURS, g["winCondition"], g["turnsPlayed"], g.get("mapSeed")))
pairs = [(k, v[0], v[1]) for k, v in blocks.items() if len(v) >= 2]
flip = [p for p in pairs if p[1][0] != p[2][0]]
ident = [p for p in pairs if p[1][:3] == p[2][:3]]
seeds_same = sum(1 for p in pairs if p[1][3] == p[2][3])
print("blocks with two v1 games: %d  same winner: %d  winner flipped: %d (%.1f%%)  identical winner/condition/turns: %d  same mapSeed: %d"
      % (len(pairs), len(pairs) - len(flip), len(flip), 100.0 * len(flip) / len(pairs), len(ident), seeds_same))
for k, a, b in flip:
    print("  flipped: %-12s %-9s first %s  second %s" % (k[0], k[2], a[:3], b[:3]))
