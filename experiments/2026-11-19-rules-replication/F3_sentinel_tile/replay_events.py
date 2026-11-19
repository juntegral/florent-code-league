"""Summarise decoded F3 replays: every fire / damage / remove event, and team ammo by round 9-13."""
import json
import sys
for path in sys.argv[1:]:
    d = json.load(open(path))
    ev = [e for e in d["events"] if e[1] in ("fire", "damage", "remove")]
    print(path, "fires", sum(e[1] == "fire" for e in ev), "damage", sum(e[1] == "damage" for e in ev))
    for e in ev:
        print("  ", e)
    print("   ammo/shots by round:", [(r["r"], r["A"]["ammo"], r["A"]["shots"], r["B"]["ammo"], r["B"]["shots"]) for r in d["rounds"] if 9 <= r["r"] <= 13])
