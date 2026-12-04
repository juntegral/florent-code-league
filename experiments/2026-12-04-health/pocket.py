"""For each of our builders at round R: its 4 neighbours as free/blocked/in enemy spike reach (nb8 of an enemy spike).
A builder whose every free neighbour is in reach is trapped by go()'s no-step-into-reach rule (builder.py:120-125).
  python3 pocket.py REPLAY TEAM R"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
from render import Game  # noqa: E402

g = Game(sys.argv[1])
tm = sys.argv[2]
r = int(sys.argv[3])
ents = g.entities(r)
occ = {}
reach = set()
for e in ents:
    occ.setdefault((e["x"], e["y"]), []).append(e)
    if e["team"] != tm and e["kind"] == "spike":
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                reach.add((e["x"] + dx, e["y"] + dy))
BLOCK = {"core", "harvester", "barrier", "spike", "sentinel", "gunner", "launcher", "builder_bot"}
for e in ents:
    if e["team"] != tm or e["kind"] != "builder_bot":
        continue
    x, y = e["x"], e["y"]
    out = []
    for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
        v = (x + dx, y + dy)
        if not (0 <= v[0] < g.w and 0 <= v[1] < g.h) or g.rows[v[1]][v[0]] in "15":
            out.append("wall")
        elif any(o["kind"] in BLOCK for o in occ.get(v, [])):
            out.append("occ")
        elif v in reach:
            out.append("REACH")
        else:
            out.append("free")
    print("r%d builder %d (%d,%d) hp %d in_reach=%s N/E/S/W: %s" % (r, e["id"], x, y, e["hp"], (x, y) in reach,
                                                                    " ".join(out)))
# safe region (free, walkable, out of enemy spike reach) each builder can walk without entering a reach
for e in ents:
    if e["team"] != tm or e["kind"] != "builder_bot":
        continue
    s = (e["x"], e["y"])
    seen = {s}
    st = [s]
    while st:
        u = st.pop()
        for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
            v = (u[0] + dx, u[1] + dy)
            if not (0 <= v[0] < g.w and 0 <= v[1] < g.h) or v in seen or g.rows[v[1]][v[0]] in "15":
                continue
            if any(o["kind"] in BLOCK - {"builder_bot"} for o in occ.get(v, [])) or v in reach:
                continue
            seen.add(v)
            st.append(v)
    print("  builder %d safe region %d tiles: %s" % (e["id"], len(seen), sorted(seen)[:12] if len(seen) < 13 else ""))
