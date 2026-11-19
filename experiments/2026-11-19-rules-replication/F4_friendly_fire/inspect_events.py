"""Print fire/damage/remove events of rounds < 40 from a replay decoded by tools/replay/decode.py (JSON)."""
import json, sys
d = json.load(open(sys.argv[1]))
for e in d["events"]:
    if e[1] in ("fire", "damage", "remove") and e[0] < 40:
        print(e)
