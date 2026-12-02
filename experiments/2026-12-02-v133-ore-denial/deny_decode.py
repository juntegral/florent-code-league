"""v133: decode opponent ore denial (spikes / barriers / mines on or next to ore) in server games.

Usage: python3 -I deny_decode.py REPLAY_DIR ROWS.jsonl OUT.jsonl [--opp TF,...] [--minver N]
For each game (scoreboard row, our seat = row['seat']), lists every opponent spike/barrier/mine whose tile is an
ore tile or orthogonally next to one, with: round, kind, tile, the ore it sits on (or the nearest-to-us ore it
touches), walking distance (4-neighbour BFS over terrain, walls and void blocked) from each core ring, Euclidean
distance to each core centre, ore cluster (8-connected ore component), who built it (build_action) and whether that
builder had been thrown before, our first arrival on/next to the ore, death round, our attack hits on it (2 Ti each),
and whether the opponent later put its own harvester on that ore. Never reads match info.
"""
import json
import os
import sys
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "replay"))
import decode  # noqa: E402

N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))


def bfs(grid, w, h, starts):
    d = {}
    q = deque()
    for s in starts:
        d[s] = 0
        q.append(s)
    while q:
        x, y = q.popleft()
        for dx, dy in N4:
            nx, ny = x + dx, y + dy
            if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in d and grid[ny][nx] not in "15":
                d[(nx, ny)] = d[(x, y)] + 1
                q.append((nx, ny))
    return d


def core_ring(c, w, h, grid):
    cx, cy = c
    out = []
    for x in range(cx - 1, cx + 3):
        for y in range(cy - 1, cy + 3):
            if cx <= x <= cx + 1 and cy <= y <= cy + 1:
                continue
            if 0 <= x < w and 0 <= y < h and grid[y][x] not in "15":
                out.append((x, y))
    return out


def clusters(ores):
    cid = {}
    k = 0
    for o in sorted(ores):
        if o in cid:
            continue
        q = [o]
        cid[o] = k
        while q:
            x, y = q.pop()
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    n = (x + dx, y + dy)
                    if n in ores and n not in cid:
                        cid[n] = k
                        q.append(n)
        k += 1
    return cid


def edist(o, c):
    return round(((o[0] - c[0] - .5) ** 2 + (o[1] - c[1] - .5) ** 2) ** .5, 1)


def analyse(path, row):
    d = decode.decode(path, with_entities=True)
    hd = d["header"]
    w, h = hd["width"], hd["height"]
    grid = hd["rows"]
    us = row["seat"]
    them = "B" if us == "A" else "A"
    cores = {c["team"]: tuple(c["pos"]) for c in hd["cores"]}
    ores = {(x, y): grid[y][x] for y in range(h) for x in range(w) if grid[y][x] in "24"}
    cid = clusters(set(ores))
    du = bfs(grid, w, h, core_ring(cores[us], w, h, grid))
    dt = bfs(grid, w, h, core_ring(cores[them], w, h, grid))
    life = {lf["id"]: lf for lf in d["lifetimes"]}
    builds = {}
    for ev in d["events"]:
        if ev[1] == "build_action":
            builds.setdefault((ev[0], ev[3], ev[6], ev[7]), ev[2])
    hits = {}
    for ev in d["events"]:
        if ev[1] == "attack" and ev[3] == us:
            hits.setdefault((ev[6], ev[7]), []).append(ev[0])
    first_near = {}
    thrown_at = {}  # builder id -> first round it moved more than one tile
    for lf in d["lifetimes"]:
        if lf["kind"] != "builder_bot":
            continue
        pts = [[lf["born"], lf["x"], lf["y"]]] + lf.get("path", [])
        px, py = lf["x"], lf["y"]
        for r, x, y in pts:
            if max(abs(x - px), abs(y - py)) > 1 and lf["id"] not in thrown_at:
                thrown_at[lf["id"]] = r
            px, py = x, y
            if lf["team"] != us:
                continue
            for (dx, dy) in ((0, 0),) + N4:
                t = (x + dx, y + dy)
                if t in ores and (t not in first_near or r < first_near[t]):
                    first_near[t] = r
    harv = {}
    for lf in d["lifetimes"]:
        if lf["kind"] == "harvester":
            harv.setdefault((lf["x"], lf["y"]), []).append((lf["born"], lf["team"]))
    out = []
    for lf in d["lifetimes"]:
        if lf["team"] != them or lf["kind"] not in ("spike", "barrier", "mine"):
            continue
        x, y = lf["x"], lf["y"]
        on = (x, y) in ores
        touch = [(x + dx, y + dy) for dx, dy in N4 if (x + dx, y + dy) in ores]
        if not on and not touch:
            continue
        ore = (x, y) if on else min(touch, key=lambda o: du.get(o, 999))
        b = builds.get((lf["born"], them, x, y))
        if b is None:
            b = builds.get((lf["born"] - 1, them, x, y))
        bl = life.get(b, {})
        thr = thrown_at.get(b)
        hs = harv.get(ore, [])
        own_h = [r for r, t in hs if t == them and r > lf["born"]]
        our_h = [r for r, t in hs if t == us]
        out.append({
            "r": lf["born"], "kind": lf["kind"], "x": x, "y": y, "on_ore": on,
            "ore": list(ore), "ore_t": "Ti" if ores[ore] == "2" else "V", "cluster": cid[ore],
            "du": du.get(ore), "dt": dt.get(ore), "du_t": du.get((x, y)), "dt_t": dt.get((x, y)),
            "eu_t": edist((x, y), cores[us]), "et_t": edist((x, y), cores[them]), "eu": edist(ore, cores[us]), "et": edist(ore, cores[them]),
            "died": lf["died"], "hp_min": lf["hp_min"], "max_hp": lf["max_hp"],
            "our_hits": len(hits.get((x, y), [])), "our_first_near": first_near.get(ore),
            "builder": b, "b_born": bl.get("born"), "b_thrown": thr if (thr is not None and thr <= lf["born"]) else None,
            "own_harv_after": min(own_h) if own_h else None, "our_harv": min(our_h) if our_h else None,
        })
    return {"cores": {k: list(v) for k, v in cores.items()}, "w": w, "h": h, "items": out,
            "winner": d["result"]["winner"], "wc": d["result"]["win_condition"],
            "ti": {t: d["result"][t.lower() + "_titanium_collected"] for t in "AB"}}


def main():
    rep, rows_p, out_p = sys.argv[1:4]
    opps = None
    minver = 0
    a = sys.argv[4:]
    if "--opp" in a:
        opps = set(a[a.index("--opp") + 1].split(","))
    if "--minver" in a:
        minver = int(a[a.index("--minver") + 1])
    rows = [json.loads(l) for l in open(rows_p)]
    have = set(os.listdir(rep))
    n = 0
    with open(out_p, "w") as f:
        for row in rows:
            if opps and row.get("opp") not in opps:
                continue
            if (row.get("version") or 0) < minver:
                continue
            fn = row["gid"] + ".replay26"
            if fn not in have:
                continue
            try:
                res = analyse(os.path.join(rep, fn), row)
            except Exception as e:  # noqa: BLE001
                print("ERR", row["gid"], e, file=sys.stderr)
                continue
            res.update({"gid": row["gid"], "map": row["map"], "seat": row["seat"], "opp": row["opp"],
                        "ver": row.get("version"), "res": row["result"]})
            f.write(json.dumps(res) + "\n")
            n += 1
    print("games", n)


if __name__ == "__main__":
    main()
