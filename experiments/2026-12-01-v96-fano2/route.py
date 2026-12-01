"""Do OUR buildings (spikes, mines, others) block our builders' walk to the centre Ti ores (11,5) / (4,10)?
BFS (8-neighbour moves, walls '1' and every building but conveyors block; ore tiles walkable) from the tiles beside my
core to a tile beside each ore, at rounds R..., with and without my spikes / my mines.
  python3 -I route.py DEC.json TEAM R ..."""
import json, sys
from collections import deque

d = json.load(open(sys.argv[1]))
team = sys.argv[2]
rows = d["header"]["rows"]
W, H = d["header"]["width"], d["header"]["height"]
core = [c for c in d["header"]["cores"] if c["team"] == team][0]["pos"]
ctiles = {(core[0] + i, core[1] + k) for i in (0, 1) for k in (0, 1)}
ORES = [(11, 5), (4, 10)]


def blocked_at(r, skip):
    out = {}
    for e in d["lifetimes"]:
        if e["kind"] in ("builder_bot", "conveyor", "core"):
            continue
        if e["born"] <= r and (e["died"] is None or e["died"] > r):
            if e["team"] == team and e["kind"] in skip:
                continue
            out[(e["x"], e["y"])] = (e["team"], e["kind"])
    return out


def dist(r, skip):
    b = blocked_at(r, skip)
    start = [(x + dx, y + dy) for x, y in ctiles for dx in (-1, 0, 1) for dy in (-1, 0, 1)]
    q = deque()
    seen = {}
    for s in start:
        if s not in ctiles and 0 <= s[0] < W and 0 <= s[1] < H and rows[s[1]][s[0]] != "1" and s not in b:
            seen[s] = 0
            q.append(s)
    while q:
        x, y = q.popleft()
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                n = (x + dx, y + dy)
                if n in seen or not (0 <= n[0] < W and 0 <= n[1] < H) or rows[n[1]][n[0]] == "1" or n in b or n in ctiles:
                    continue
                seen[n] = seen[(x, y)] + 1
                q.append(n)
    res = []
    for o in ORES:
        ds = [seen[(o[0] + dx, o[1] + dy)] for dx in (-1, 0, 1) for dy in (-1, 0, 1)
              if (dx or dy) and (o[0] + dx, o[1] + dy) in seen]
        res.append(min(ds) if ds else None)
    return res, b


for r in map(int, sys.argv[3:]):
    full, b = dist(r, ())
    nospk, _ = dist(r, ("spike",))
    nomine, _ = dist(r, ("mine",))
    noboth, _ = dist(r, ("spike", "mine"))
    mine = sorted((k, v[1]) for k, v in b.items() if v[0] == team and v[1] in ("spike", "mine"))
    print("r%d steps to beside (11,5),(4,10): as is %s | without my spikes %s | without my mines %s | without both %s"
          % (r, full, nospk, nomine, noboth))
    print("   my spikes/mines:", mine)
