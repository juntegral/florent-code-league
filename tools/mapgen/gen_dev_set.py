"""Generate a varied set of development maps as PNGs for the official map editor.

Why: three dev maps give almost no variety (with deterministic bots --seed barely changes a game,
experiments/2026-11-19-env/m7_seed_effect.txt), so measurements need many maps. These are NOT the
competition pool; they only spread size, symmetry, wall density and ore count.

Each map: size from SIZES (some non-square), symmetry rot180 / mirror-x / mirror-y, one 2x2 core
per team, titanium ore about area/45 per side, 1-2 voltium ore per side near the dividing line,
wall segments 0-12% of the area. A map is kept only if every ore and the enemy core are reachable
on foot from the core. Deterministic: random.Random(GEN_SEED).

Usage (OUT_DIR is a scratch folder; PNGs, ASCII pictures and manifest.json are written there):
  python3 tools/mapgen/gen_dev_set.py OUT_DIR
Convert to .map26 with the official map editor, as the first three maps were made:
  (cd .venv/lib/python3.13/site-packages/fcode/data/visualiser && python3 -m http.server 8765 --bind 127.0.0.1 &)
  (cd OUT_DIR && NODE_PATH=/opt/node-tools/node_modules node <repo>/tools/mapgen/conv.js $(ls *.png | sed 's/\.png$//'))
then copy OUT_DIR/*.map26 to maps/dev/, manifest.json to tools/mapgen/gen_dev_set.manifest.json and the
*.txt pictures to tools/mapgen/gen_dev_set_ascii/. Checked by experiments/2026-11-19-env/m9_new_maps.py.
"""
import json
import os
import random
import sys
from collections import deque

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mkpng_lib import png  # noqa: E402

GEN_SEED = 20261119
SIZES = [(8, 8), (10, 10), (12, 12), (14, 14), (16, 16), (18, 18), (20, 20), (24, 24), (30, 30),
         (16, 10), (24, 14), (30, 20), (12, 20), (20, 30)]
SYMS = ["rot", "mx", "my"]


def mirror(sym, x, y, w, h):
    if sym == "rot":
        return w - 1 - x, h - 1 - y
    if sym == "mx":
        return w - 1 - x, y
    return x, h - 1 - y


def own_half(sym, x, y, w, h):
    """True if (x, y) is strictly on team A's side of the dividing line."""
    if sym == "my":
        return y < h // 2
    return x < w // 2  # rot and mx: split by columns


def make(rng, w, h, sym):
    g = [["."] * w for _ in range(h)]
    # core A: 2x2 fully inside A's half, at least one tile from the edge when the size allows
    for _ in range(200):
        cx = rng.randrange(1 if w > 8 else 0, max(2, w // 2 - 2))
        cy = rng.randrange(1 if h > 8 else 0, max(2, (h // 2 - 2) if sym == "my" else h - 3))
        tiles = [(cx, cy), (cx + 1, cy), (cx, cy + 1), (cx + 1, cy + 1)]
        if all(own_half(sym, x, y, w, h) and 0 <= x < w and 0 <= y < h for x, y in tiles):
            break
    else:
        return None
    ring = {(x + dx, y + dy) for x, y in tiles for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
    half = [(x, y) for y in range(h) for x in range(w) if own_half(sym, x, y, w, h) and (x, y) not in ring]
    if len(half) < 8:
        return None
    area = w * h
    # walls: short straight segments
    target_walls = int(area / 2 * rng.choice([0.0, 0.0, 0.04, 0.08, 0.12]))
    walls = set()
    tries = 0
    while len(walls) < target_walls and tries < 500:
        tries += 1
        x, y = rng.choice(half)
        dx, dy = rng.choice([(1, 0), (0, 1)])
        for i in range(rng.randrange(2, 6)):
            q = (x + dx * i, y + dy * i)
            if q in ring or not (0 <= q[0] < w and 0 <= q[1] < h) or not own_half(sym, q[0], q[1], w, h):
                break
            walls.add(q)
    free = [p for p in half if p not in walls]
    n_ti = max(2, round(area / 45 / 1) // 2 + rng.choice([-1, 0, 0, 1]))
    n_v = rng.choice([1, 1, 2]) if area >= 100 else 1
    if len(free) < n_ti + n_v + 2:
        return None
    ti = set(rng.sample(free, n_ti))
    # voltium near the dividing line: pick from the free tiles closest to it
    def dist_line(p):
        return (h // 2 - 1 - p[1]) if sym == "my" else (w // 2 - 1 - p[0])
    near = sorted((p for p in free if p not in ti), key=lambda p: (dist_line(p), rng.random()))
    vo = set(near[: max(n_v * 3, 3)][i] for i in rng.sample(range(min(len(near), max(n_v * 3, 3))), n_v))
    for (x, y) in walls:
        g[y][x] = "#"
    for (x, y) in ti:
        g[y][x] = "T"
    for (x, y) in vo:
        g[y][x] = "V"
    for (x, y) in tiles:
        g[y][x] = "A"
    src = [r[:] for r in g]
    for y in range(h):
        for x in range(w):
            c = src[y][x]
            if c == ".":
                continue
            mx_, my_ = mirror(sym, x, y, w, h)
            if src[my_][mx_] != "." and (mx_, my_) != (x, y):
                return None  # a feature would land on another feature
            g[my_][mx_] = {"A": "B"}.get(c, c)
    # reachability on foot from next to core A: every ore and the ring of core B
    start = next(((x, y) for (x, y) in sorted(ring) if 0 <= x < w and 0 <= y < h and g[y][x] in ".TV"), None)
    if start is None:
        return None
    seen = {start}
    dq = deque([start])
    while dq:
        x, y = dq.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (x + dx, y + dy)
            if 0 <= q[0] < w and 0 <= q[1] < h and q not in seen and g[q[1]][q[0]] in ".TV":
                seen.add(q)
                dq.append(q)
    need = [(x, y) for y in range(h) for x in range(w) if g[y][x] in "TV"]
    bx, by = mirror(sym, tiles[0][0], tiles[0][1], w, h)
    b_ring_ok = any((bx + dx, by + dy) in seen for dx in (-2, -1, 0, 1, 2) for dy in (-2, -1, 0, 1, 2))
    if not all(p in seen for p in need) or not b_ring_ok:
        return None
    rows = ["".join(r) for r in g]
    return {"rows": rows, "core_a": [cx, cy], "ti_per_side": n_ti, "v_per_side": n_v, "walls_per_side": len(walls)}


def main(out_dir):
    rng = random.Random(GEN_SEED)
    os.makedirs(out_dir, exist_ok=True)
    manifest = []
    k = 0
    for (w, h) in SIZES:
        for sym in SYMS:
            if (w, h) in ((8, 8), (10, 10), (14, 14), (18, 18), (16, 10), (12, 20), (30, 30), (20, 30)) and sym != SYMS[k % 3]:
                continue  # one symmetry for these sizes, all three for the rest
            m = None
            for _ in range(300):
                m = make(rng, w, h, sym)
                if m:
                    break
            if not m:
                print("skip", w, h, sym)
                continue
            name = f"gen_{sym}_{w}x{h}"
            png(m["rows"], os.path.join(out_dir, name + ".png"))
            with open(os.path.join(out_dir, name + ".txt"), "w") as f:
                f.write("\n".join(m["rows"]) + "\n")
            manifest.append({"name": name, "w": w, "h": h, "sym": sym, "core_a": m["core_a"],
                             "ti_per_side": m["ti_per_side"], "v_per_side": m["v_per_side"],
                             "walls_per_side": m["walls_per_side"]})
        k += 1
    json.dump(manifest, open(os.path.join(out_dir, "manifest.json"), "w"), indent=1)
    for m in manifest:
        print(m)
    print(len(manifest), "maps")


if __name__ == "__main__":
    main(sys.argv[1])
