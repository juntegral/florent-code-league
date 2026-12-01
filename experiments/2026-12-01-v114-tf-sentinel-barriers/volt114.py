"""v114 idea 3 check (Voltium denial by a barrier on TF's Voltium ore before TF's harvester): per cell, each Voltium ore
TF harvested in the v70+ server losses (first build round), and the 4-way walk distance (walls / void blocked, buildings
ignored) from each core's spawn ring to a tile beside that ore. A barrier needs my builder beside the ore one round
before TF's build: my distance + my builder's spawn round + 1 < TF's round is the least condition (inferred).
  python3 -I volt114.py DEC_DIR"""
import collections
import json
import os
import sys

D = sys.argv[1]
ROWS = [json.loads(l) for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "ops",
                                                  "scoreboard_rows.jsonl"))]


def dist_from(rows, W, H, core):
    cx, cy = core
    foot = {(cx + i, cy + j) for i in (0, 1) for j in (0, 1)}
    ring = [(cx + i, cy + j) for i in range(-1, 3) for j in range(-1, 3) if (cx + i, cy + j) not in foot]
    q = collections.deque()
    dd = {}
    for t in ring:
        if 0 <= t[0] < W and 0 <= t[1] < H and rows[t[1]][t[0]] in "024":
            dd[t] = 0
            q.append(t)
    while q:
        x, y = q.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            a, b = x + dx, y + dy
            if 0 <= a < W and 0 <= b < H and (a, b) not in dd and rows[b][a] in "024":
                dd[(a, b)] = dd[(x, y)] + 1
                q.append((a, b))
    return dd


for m, us in (("hallands", "B"), ("tjorn", "A"), ("tjorn", "B"), ("fano", "B")):
    them = "B" if us == "A" else "A"
    first = {}
    hdr = None
    for r in ROWS:
        if r.get("opp") != "TF" or (r.get("version") or 0) < 70 or r["map"] != m or r["seat"] != us or r["result"] == 1:
            continue
        p = os.path.join(D, r["gid"] + ".json")
        if not os.path.exists(p):
            continue
        d = json.load(open(p))
        hdr = d["header"]
        for e in d["lifetimes"]:
            if e["team"] == them and e["kind"] == "harvester" and hdr["rows"][e["y"]][e["x"]] == "4":
                t = (e["x"], e["y"])
                first[t] = min(first.get(t, 10 ** 6), e["born"])
    rows, W, H = hdr["rows"], hdr["width"], hdr["height"]
    cores = {c["team"]: tuple(c["pos"]) for c in hdr["cores"]}
    du, dt = dist_from(rows, W, H, cores[us]), dist_from(rows, W, H, cores[them])
    print("=== %s us %s (core %s), TF core %s" % (m, us, cores[us], cores[them]))
    for t, b in sorted(first.items(), key=lambda kv: kv[1]):
        nb = [(t[0] + dx, t[1] + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]
        mu = min([du[n] for n in nb if n in du] or [None])
        mt = min([dt[n] for n in nb if n in dt] or [None])
        print("  V ore %-7s TF harvester first r%-4d walk to beside it: us %s, TF %s" % ("%d,%d" % t, b, mu, mt))
