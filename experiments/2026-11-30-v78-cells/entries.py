"""Where TEAM's builders enter a region (first tile inside, round) and the tiles they stood on there, from a replay.
  python3 -I experiments/2026-11-30-v78-cells/entries.py REPLAY TEAM 'y>=14' [RMAX]"""
import os, sys
from collections import Counter
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, ROOT + "/tools/replay")
import decode  # noqa: E402

rep, team, cond = sys.argv[1:4]
rmax = int(sys.argv[4]) if len(sys.argv) > 4 else 1000
f = eval("lambda x, y: " + cond)
d = decode.decode(rep, with_entities=True)
life = d["lifetimes"]
life = list(life.values()) if isinstance(life, dict) else life
first, stood = [], Counter()
for L in life:
    if L["team"] != team or L["kind"] != "builder_bot":
        continue
    path = [(L["born"], L["x"], L["y"])] + [tuple(p) for p in L.get("path", [])]
    ins = [(r, x, y) for r, x, y in path if f(x, y) and r <= rmax]
    if ins:
        first.append((ins[0][0], ins[0][1], ins[0][2], L["born"], L["died"]))
        for r, x, y in ins:
            stood[(x, y)] += 1
print("entries (round, x, y, born, died):", sorted(first))
print("first-tile counts:", Counter((x, y) for _, x, y, _, _ in first).most_common())
print("stood (steps):", stood.most_common(25))
ba = Counter()
for e in d["events"]:
    if e[1] == "build_action" and e[3] == team and f(e[4], e[5]) and e[0] <= rmax:
        ba[(e[4], e[5])] += 1
print("build-from tiles:", ba.most_common(20))
