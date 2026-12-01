"""v114 barrier tiles per cell: TF's core-shooting sentinel tiles from the server losses (decoded, --entities) minus the
tiles a barrier must not take: my core's spawn ring (Chebyshev 1 of the 2x2 core), ore tiles, and any tile whose barrier
(with the ones kept before it, in TF build-round order) cuts a tile off from my core's ring (4-way walk over non-wall,
non-void tiles; buildings ignored). Prints, per cell, each TF tile with its build rounds and shots and the verdict.
  python3 -I tiles114.py DEC_DIR"""
import collections
import json
import os
import sys

D = sys.argv[1]
ROWS = [json.loads(l) for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "ops",
                                                  "scoreboard_rows.jsonl"))]
CELLS = [("hallands", "B"), ("tjorn", "A"), ("tjorn", "B"), ("fano", "B")]


def reach(rows, W, H, start, blocked):
    seen = set(start)
    q = collections.deque(start)
    while q:
        x, y = q.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            a, b = x + dx, y + dy
            if 0 <= a < W and 0 <= b < H and (a, b) not in seen and (a, b) not in blocked and rows[b][a] in "024":
                seen.add((a, b))
                q.append((a, b))
    return seen


for m, us in CELLS:
    them = "B" if us == "A" else "A"
    tiles = collections.defaultdict(lambda: {"born": [], "shots": 0, "games": set()})
    hdr = None
    n = 0
    for r in ROWS:
        if r.get("opp") != "TF" or (r.get("version") or 0) < 70 or r["map"] != m or r["seat"] != us or r["result"] == 1:
            continue
        p = os.path.join(D, r["gid"] + ".json")
        if not os.path.exists(p):
            continue
        d = json.load(open(p))
        n += 1
        hdr = d["header"]
        cp = [c["pos"] for c in hdr["cores"] if c["team"] == us][0]
        foot = {(cp[0] + i, cp[1] + j) for i in (0, 1) for j in (0, 1)}
        sh = collections.Counter()
        for ev in d["events"]:
            if ev[1] == "fire" and ev[2] == them and ev[3] == "sentinel" and (ev[6], ev[7]) in foot:
                sh[(ev[4], ev[5])] += 1
        for e in d["lifetimes"]:
            t = (e["x"], e["y"])
            if e["team"] == them and e["kind"] == "sentinel" and t in sh:
                tiles[t]["born"].append(e["born"])
                tiles[t]["shots"] += sh[t]
                tiles[t]["games"].add(r["gid"])
    rows, W, H = hdr["rows"], hdr["width"], hdr["height"]
    cx, cy = cp
    ring = {(cx + i, cy + j) for i in range(-1, 3) for j in range(-1, 3)} - foot
    start = [t for t in ring if rows[t[1]][t[0]] in "024"]
    full = reach(rows, W, H, start, set())
    kept = []
    print("=== %s %s (core %d,%d): %d server losses v70+" % (m, us, cx, cy, n))
    for t, v in sorted(tiles.items(), key=lambda kv: min(kv[1]["born"])):
        why = None
        if t in ring:
            why = "spawn ring"
        elif rows[t[1]][t[0]] in "24":
            why = "ore"
        elif len(reach(rows, W, H, start, set(kept) | {t})) < len(full) - len(kept) - 1:
            why = "cuts my walk"
        if why is None:
            kept.append(t)
        print("  %-8s born %-28s games %d shots %3d -> %s" % ("%d,%d" % t, ",".join("r%d" % b for b in sorted(set(v["born"]))),
                                                              len(v["games"]), v["shots"], why or "barrier"))
    print("  barrier list:", kept)
