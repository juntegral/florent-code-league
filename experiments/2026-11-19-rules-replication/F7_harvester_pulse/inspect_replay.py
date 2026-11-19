"""Summarise decoded replays (tools/replay/decode.py output): rounds where team titanium_collected rose,
harvester place/remove counts, final numbers. Usage: python3 -I inspect_replay.py DECODED.json TEAM [N]"""
import json, sys
d = json.load(open(sys.argv[1])); tm = sys.argv[2]; n = int(sys.argv[3]) if len(sys.argv) > 3 else 12
rows = d["rounds"]; prev = 0; rises = []
for row in rows:
    c = row[tm]["titanium_collected"]
    if c != prev:
        rises.append((row["r"], c - prev))
    prev = c
pl = sum(1 for e in d["events"] if e[1] == "place" and e[3] == tm and e[4] == "harvester")
rm = sum(1 for e in d["events"] if e[1] == "remove" and e[3] == tm and e[4] == "harvester")
print("team", tm, "collected_rises", len(rises), "total", prev, "first", rises[:n])
print("team", tm, "harvester place", pl, "remove", rm)
print("team", tm, "rounds 0-9 (r, titanium, collected):", [(r["r"], r[tm]["titanium"], r[tm]["titanium_collected"]) for r in rows[:10]])
gaps = {}
for (a, _), (b, _) in zip(rises, rises[1:]):
    gaps[b - a] = gaps.get(b - a, 0) + 1
print("team", tm, "gaps between collection rounds:", dict(sorted(gaps.items())), "sizes:", sorted(set(s for _, s in rises)))
print("result", d["result"])
