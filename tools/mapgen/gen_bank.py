"""Map bank generator: 60 maps in maps/bank/ for the improvement loop (docs/loop-v0.md section 2).

Why: the loop needs maps nobody tuned on. The competition pool has 15 maps, five of them sealed, so the bank imitates the
pool's *kinds* (profile of the ten pool maps that are not sealed, maps/bank/pool_profile.json: sizes, symmetry, wall and ore
density, islands with the economy game mode) without copying any pool map. The bank is not the pool; docs/loop-v0.md section 6 says so.

Kinds covered (counts are checked by loop/tests/test_bank.py): sizes 8x8 .. 30x30 (square and not), symmetry rot / mx / my,
wall density none / sparse / medium / heavy, ore scattered or in blocks, and islands: a pit across the middle
(map editor "Break the board in two"), as economy-mode islands (like the two pool maps with a pit) and as standard-mode
islands with a narrow (<= 2, a Launcher can throw over) or wide pit. A pit map is stored the way the editor stores it:
the tile grid is unchanged and `pit` = (axis, at = half the board, width); the engine widens the board when it loads it.

Deterministic: random.Random(GEN_SEED). Maps that fail the checks (every ore and, on a whole board, the enemy core reachable on
foot) are redrawn.
Usage:  python3 -I tools/mapgen/gen_bank.py            (writes maps/bank/*.map26, maps/bank/index.json, tools/mapgen/bank_ascii/)
"""
import hashlib
import json
import os
import random
import sys
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import mapcodec as mc  # noqa: E402

GEN_SEED = 20261120
N_MAPS = 60
N_SELECT_GROUP = 5          # the part of the bank that starts as the "select" bundle (chosen by a hash rule, not by content)
BANK_DIR = os.path.join(ROOT, "maps", "bank")
ASCII_DIR = os.path.join(HERE, "bank_ascii")

SIZES_SMALL = [(8, 8), (10, 10), (12, 12), (10, 14), (12, 8), (14, 10), (12, 16)]
SIZES_MID = [(14, 14), (16, 16), (18, 18), (20, 20), (16, 22), (22, 16), (18, 24), (20, 14)]
SIZES_LARGE = [(22, 22), (24, 24), (26, 26), (28, 28), (30, 30), (30, 20), (20, 30), (28, 22), (26, 18)]
SYMS = ["rot", "mx", "my"]
SYM_CODE = {"rot": 0, "mx": 1, "my": 2}
WALL_STYLES = {"none": 0.0, "sparse": 0.04, "medium": 0.10, "heavy": 0.40}   # share of the board (before mirroring)
ORE_FRACS = [0.025, 0.035, 0.045, 0.055]


def mirror(sym, x, y, w, h):
    if sym == "rot":
        return w - 1 - x, h - 1 - y
    if sym == "mx":
        return w - 1 - x, y
    return x, h - 1 - y


def own_half(sym, x, y, w, h):
    return y < h // 2 if sym == "my" else x < w // 2


def recipes(rng):
    """The 60 recipes: every combination of the listed kinds appears, order shuffled by rng."""
    rec = []
    # 12 island maps: 8 economy (like the pool's pit maps), 2 standard with a narrow pit, 2 standard with a wide pit
    pit_kinds = [("eco", None)] * 8 + [("std", 1), ("std", 2), ("std", 4), ("std", 6)]
    for i, (mode, pw) in enumerate(pit_kinds):
        sym = SYMS[i % 3]
        size = rng.choice([s for s in SIZES_MID + SIZES_LARGE if (s[1] if sym == "my" else s[0]) % 2 == 0 and max(s) <= 28])
        width = pw if pw else rng.choice([2, 3, 4, 5, 6])
        rec.append(dict(size=size, sym=sym, pit=dict(width=width, axis="y" if sym == "my" else "x"),
                        economy=(mode == "eco"), wall=rng.choice(["none", "sparse", "sparse", "medium"]),
                        ore_frac=rng.choice([0.04, 0.055, 0.07]), blocks=rng.random() < 0.5))
    # 48 whole boards: sizes 12 small / 14 mid / 22 large -> 48, symmetry cycled, walls cycled
    sizes = [rng.choice(SIZES_SMALL) for _ in range(10)] + [rng.choice(SIZES_MID) for _ in range(14)] \
        + [rng.choice(SIZES_LARGE) for _ in range(24)]
    sizes[0], sizes[1], sizes[2] = (8, 8), (30, 30), (12, 8)          # the extremes are always present
    rng.shuffle(sizes)
    walls = ["none", "sparse", "medium", "heavy"]
    for i, size in enumerate(sizes):
        rec.append(dict(size=size, sym=SYMS[i % 3], pit=None, economy=False, wall=walls[(i // 3) % 4],
                        ore_frac=rng.choice(ORE_FRACS), blocks=(i % 5 == 0)))
    rng.shuffle(rec)
    return rec


def reach(g, w, h, starts, passable):
    seen = set(starts)
    dq = deque(starts)
    while dq:
        x, y = dq.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (x + dx, y + dy)
            if 0 <= q[0] < w and 0 <= q[1] < h and q not in seen and g[q[1]][q[0]] in passable:
                seen.add(q)
                dq.append(q)
    return seen


def make(rng, r):
    w, h = r["size"]
    sym = r["sym"]
    g = [["."] * w for _ in range(h)]
    # core A: a 2x2 block wholly inside A's half; the pool keeps cores 1-3 tiles from the edge
    xs_max = (w // 2 - 2) if sym != "my" else w - 2
    ys_max = (h // 2 - 2) if sym == "my" else h - 2
    if xs_max < 0 or ys_max < 0:
        return None
    cx = rng.randint(0 if w <= 10 else 1, max(0 if w <= 10 else 1, min(xs_max, 4 + w // 6)))
    cy = rng.randint(0 if h <= 10 else 1, max(0 if h <= 10 else 1, min(ys_max, h - 2 if sym != "my" else 4 + h // 6)))
    core_a = [(cx + dx, cy + dy) for dx in (0, 1) for dy in (0, 1)]
    if not all(own_half(sym, x, y, w, h) for x, y in core_a):
        return None
    # the mirrored core's top-left corner; the two cores must stand at least two tiles apart (the editor refuses closer ones)
    bx = {"rot": w - 2 - cx, "mx": w - 2 - cx, "my": cx}[sym]
    by = {"rot": h - 2 - cy, "mx": cy, "my": h - 2 - cy}[sym]
    if max(abs(bx - cx), abs(by - cy)) < 4:
        return None
    ring = {(x + dx, y + dy) for x, y in core_a for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
    half = [(x, y) for y in range(h) for x in range(w) if own_half(sym, x, y, w, h) and (x, y) not in ring]
    area = w * h
    # walls: segments for sparse / medium, scattered cells plus segments for heavy
    walls = set()
    target = int(area / 2 * WALL_STYLES[r["wall"]])
    tries = 0
    while len(walls) < target and tries < 4000:
        tries += 1
        x, y = rng.choice(half)
        dx, dy = rng.choice([(1, 0), (0, 1)])
        for i in range(rng.randint(1, 3) if r["wall"] == "heavy" else rng.randint(2, 5)):
            q = (x + dx * i, y + dy * i)
            if q in ring or not (0 <= q[0] < w and 0 <= q[1] < h) or not own_half(sym, q[0], q[1], w, h):
                break
            walls.add(q)
    free = [p for p in half if p not in walls]
    n_ore = max(3, round(area * r["ore_frac"] / 2))
    n_v = max(1, round(n_ore * rng.choice([0.25, 0.35, 0.45])))
    n_ti = max(2, n_ore - n_v)
    if len(free) < n_ore + 4:
        return None
    ti, vo = set(), set()
    if r["blocks"]:       # ore in blocks of 2 to 6 tiles, like the pool's inari
        while len(ti) < n_ti:
            x, y = rng.choice(free)
            bw, bh = rng.choice([(2, 1), (2, 2), (3, 1), (5, 2)])
            cells = [(x + i, y + j) for i in range(bw) for j in range(bh)]
            if all(c in set(free) and c not in walls for c in cells):
                ti.update(cells)
    else:
        ti = set(rng.sample(free, n_ti))

    def dist_line(p):
        return (h // 2 - 1 - p[1]) if sym == "my" else (w // 2 - 1 - p[0])
    near = sorted((p for p in free if p not in ti), key=lambda p: (dist_line(p), rng.random()))
    pool = near[:max(n_v * 3, 4)]
    vo = set(rng.sample(pool, min(n_v, len(pool))))
    for x, y in walls:
        g[y][x] = "#"
    for x, y in ti:
        g[y][x] = "T"
    for x, y in vo:
        g[y][x] = "V"
    for x, y in core_a:
        g[y][x] = "A"
    src = [row[:] for row in g]
    for y in range(h):
        for x in range(w):
            c = src[y][x]
            if c == ".":
                continue
            mx_, my_ = mirror(sym, x, y, w, h)
            if src[my_][mx_] != "." and (mx_, my_) != (x, y):
                return None
            g[my_][mx_] = {"A": "B"}.get(c, c)
    start_a = next(((x, y) for (x, y) in sorted(ring) if 0 <= x < w and 0 <= y < h and g[y][x] in ".TV"), None)
    if start_a is None:
        return None
    seen = reach(g, w, h, [start_a], ".TV")
    own_ore = [(x, y) for y in range(h) for x in range(w) if g[y][x] in "TV" and own_half(sym, x, y, w, h)]
    if not all(p in seen for p in own_ore):
        return None
    if r["pit"] is None:
        # whole board: the enemy core and all ore must be reachable (a 1-tile ring check as in gen_dev_set.py)
        need = [(x, y) for y in range(h) for x in range(w) if g[y][x] in "TV"]
        if not all(p in seen for p in need):
            return None
        if not any((bx + dx, by + dy) in seen for dx in (-1, 0, 1, 2) for dy in (-1, 0, 1, 2)):
            return None
    # tiles for the codec: no core letters (cores are separate), walls 1, Ti 2, V 4
    code = {".": mc.EMPTY, "#": mc.WALL, "T": mc.TI, "V": mc.VOLT, "A": mc.EMPTY, "B": mc.EMPTY}
    rows = [[code[c] for c in row] for row in g]
    pit = None
    if r["pit"]:
        pit = {"axis": r["pit"]["axis"], "at": (h // 2 if r["pit"]["axis"] == "y" else w // 2), "width": r["pit"]["width"]}
    return {"rows": rows, "ascii": ["".join(row) for row in g], "cores": [(0, cx, cy), (1, bx, by)],
            "symmetry": SYM_CODE[sym], "game_mode": 1 if r["economy"] else 0, "pit": pit, "width": w, "height": h}


def size_class(w, h):
    a = max(w, h)
    return "small" if a <= 12 else ("mid" if a <= 20 else "large")


def main():
    rng = random.Random(GEN_SEED)
    os.makedirs(BANK_DIR, exist_ok=True)
    os.makedirs(ASCII_DIR, exist_ok=True)
    recs = recipes(rng)
    index, names = [], set()
    for k, r in enumerate(recs):
        m = None
        for _ in range(500):
            m = make(rng, r)
            if m:
                break
        if not m:
            raise SystemExit("could not make recipe %d %r" % (k, r))
        w, h = r["size"]
        tag = "_isl" if r["pit"] else ""
        name = "b%02d_%s_%dx%d%s" % (k, r["sym"], w, h, tag)
        assert name not in names
        names.add(name)
        data = mc.encode(m)
        path = os.path.join(BANK_DIR, name + ".map26")
        with open(path, "wb") as f:
            f.write(data)
        with open(os.path.join(ASCII_DIR, name + ".txt"), "w") as f:
            f.write("\n".join(m["ascii"]) + "\n")
        prof = mc.profile(mc.decode(data))
        index.append({"name": "bank/" + name, "file": "maps/bank/%s.map26" % name, "w": w, "h": h, "sym": r["sym"],
                      "size_class": size_class(w, h), "wall_style": r["wall"], "walls": prof["walls"], "wall_frac": prof["wall_frac"],
                      "ti": prof["ti"], "volt": prof["volt"], "ore_blocks": bool(r["blocks"]), "pit": m["pit"],
                      "economy": bool(r["economy"]), "sha256": hashlib.sha256(data).hexdigest(), "check": "unchecked"})
    # the select bundle: first N by a hash rule that does not look at content (same idea as harness/pool_split.json)
    order = sorted(index, key=lambda e: hashlib.sha256(("florent-bank-split-v1:" + e["name"]).encode()).hexdigest())
    sel = {e["name"] for e in order[:N_SELECT_GROUP]}
    for e in index:
        e["group"] = "select" if e["name"] in sel else "fresh"
    index.sort(key=lambda e: e["name"])
    doc = {"generator": "tools/mapgen/gen_bank.py", "gen_seed": GEN_SEED,
           "split_rule": "sorted by sha256('florent-bank-split-v1:'+name); first %d are the select group, the rest are fresh" % N_SELECT_GROUP,
           "maps": index}
    with open(os.path.join(BANK_DIR, "index.json"), "w") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(len(index), "maps written to", BANK_DIR)


if __name__ == "__main__":
    main()
