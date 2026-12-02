"""What the core saw at r0 against TF's opening builder count (one game per map and TF seat).

  python3 -I experiments/2026-12-02-v16/tf_open.py REPLAY_LIST [--rows ops/scoreboard_rows.jsonl]

Per (map, TF seat): opening builders k (consecutive spawns from r0, gap <= 2), map size, Ti / Voltium ore tiles within
the core's vision (r^2 36 from the core's 2x2 centre... measured from the nearest core tile), their 8-connected clusters,
ore tiles on TF's half and their clusters, walkable tiles on TF's half, and the mean walking distance (BFS, cardinal)
from the core ring to the TF-half Ti ores."""
import json
import os
import sys
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402

args = sys.argv[1:]
idx = {os.path.basename(p).replace(".replay26", ""): p for p in open(args[0]).read().split()}
rp = args[args.index("--rows") + 1] if "--rows" in args else os.path.join(ROOT, "ops", "scoreboard_rows.jsonl")
rows = [json.loads(ln) for ln in open(rp)]
rows = [r for r in rows if r.get("opp") == "TF" and r["gid"] in idx]
rows.sort(key=lambda r: (r["map"], -(r.get("ver") or 0)))
done = set()


def clusters(tiles):
    s = set(tiles)
    n = 0
    while s:
        n += 1
        dq = deque([s.pop()])
        while dq:
            x, y = dq.popleft()
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    v = (x + dx, y + dy)
                    if v in s:
                        s.remove(v)
                        dq.append(v)
    return n


for r in rows:
    tf = "B" if r["seat"] == "A" else "A"
    if (r["map"], tf) in done:
        continue
    done.add((r["map"], tf))
    d = decode.decode(idx[r["gid"]])
    h = d["header"]
    W, H = h["width"], h["height"]
    grid = h["rows"]
    cores = {c["team"]: c["pos"] for c in h["cores"]}
    me, op = cores[tf], cores["B" if tf == "A" else "A"]
    ctiles = [(me[0] + a, me[1] + b) for a in (0, 1) for b in (0, 1)]
    sp = [e[0] for e in d["events"] if e[1] == "place" and e[3] == tf and e[4] == "builder_bot"]
    k = 0
    last = -1
    for s in sp:
        if s - last > 2 and k:
            break
        k += 1
        last = s

    def d2c(x, y, c):
        return min((x - cx) ** 2 + (y - cy) ** 2 for cx, cy in [(c[0] + a, c[1] + b) for a in (0, 1) for b in (0, 1)])

    vis_ti, vis_v, half_ti = [], [], []
    walk = 0
    for y in range(H):
        for x in range(W):
            c = grid[y][x]
            mine = d2c(x, y, me) < d2c(x, y, op)
            if c in "024" and mine:
                walk += 1
            if c == "2" and mine:
                half_ti.append((x, y))
            if d2c(x, y, me) <= 36:
                if c == "2":
                    vis_ti.append((x, y))
                elif c == "4":
                    vis_v.append((x, y))
    # BFS from the core ring over walkable tiles (empty / ore are standable? ore tiles are walkable until built on)
    dist = {}
    dq = deque()
    for (x, y) in ctiles:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            v = (x + dx, y + dy)
            if v not in ctiles and 0 <= v[0] < W and 0 <= v[1] < H and grid[v[1]][v[0]] in "024":
                dist[v] = 1
                dq.append(v)
    while dq:
        u = dq.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            v = (u[0] + dx, u[1] + dy)
            if v in dist or v in ctiles or not (0 <= v[0] < W and 0 <= v[1] < H) or grid[v[1]][v[0]] not in "024":
                continue
            dist[v] = dist[u] + 1
            dq.append(v)
    reach = [dist[t] for t in half_ti if t in dist]
    print("%-10s %s %2dx%-2d k=%d spawns=%s vis_ti=%2d(%d cl) vis_v=%d half_ti=%2d(%d cl) reach=%d mean_walk=%.1f "
          "walkable_half=%d" % (r["map"], tf, W, H, k, sp[:6], len(vis_ti), clusters(vis_ti), len(vis_v), len(half_ti),
                                clusters(half_ti), len(reach), (sum(reach) / len(reach)) if reach else -1, walk))
