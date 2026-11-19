"""Map bank generator: maps in maps/bank/ for the improvement loop (docs/loop-v0.md section 2). The first 60 (b00..b59) come from
`build_base`; `extend` adds more (b060.., GEN_SEED_EXT) up to N_TOTAL without touching the first 60 files or index entries.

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
Extension (b060..): the pool profile has mostly large maps, rot symmetry, wall densities up to 0.45, two pit maps (both economy) and
three maps with a side of 31..38 (one of them, inari, is 38x24 stored, 44x24 once the 6-wide pit is inserted). So the extension has
~15% maps with a stored side of 31..48 ("xl"), ~70% of the rest large (22..30), rot 50% / mx 30% / my 20%, a "dense" wall style
(0.20) next to the old four, ~20% pit maps (80% of them economy mode), and five more maps join the select group (hash rule inside
five kinds that mimic the pool's kinds). Stored side + pit width stays below 64 (the bots' coordinates are 6 bits, docs/decisions.md).
Usage:  python3 -I tools/mapgen/gen_bank.py            (writes maps/bank/*.map26, maps/bank/index.json, tools/mapgen/bank_ascii/;
                                                        an index with 60 maps is extended to N_TOTAL, one with N_TOTAL is left alone)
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
GEN_SEED_EXT = 20261121
N_MAPS = 60
N_TOTAL = 320
N_SELECT_GROUP = 5          # the part of the bank that starts as the "select" bundle (chosen by a hash rule, not by content)
BANK_DIR = os.path.join(ROOT, "maps", "bank")
ASCII_DIR = os.path.join(HERE, "bank_ascii")

SIZES_SMALL = [(8, 8), (10, 10), (12, 12), (10, 14), (12, 8), (14, 10), (12, 16)]
SIZES_MID = [(14, 14), (16, 16), (18, 18), (20, 20), (16, 22), (22, 16), (18, 24), (20, 14)]
SIZES_LARGE = [(22, 22), (24, 24), (26, 26), (28, 28), (30, 30), (30, 20), (20, 30), (28, 22), (26, 18)]
SYMS = ["rot", "mx", "my"]
SYM_CODE = {"rot": 0, "mx": 1, "my": 2}
WALL_STYLES = {"none": 0.0, "sparse": 0.04, "medium": 0.10, "dense": 0.20, "heavy": 0.40}   # share of the board (before mirroring)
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
        free_set, guard = set(free), 0
        while len(ti) < n_ti:
            x, y = rng.choice(free)
            bw, bh = rng.choice([(2, 1), (2, 2), (3, 1), (5, 2)])
            cells = [(x + i, y + j) for i in range(bw) for j in range(bh)]
            if all(c in free_set and c not in walls for c in cells):
                ti.update(cells)
            guard += 1
            if guard > 20000:
                return None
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
    return "small" if a <= 12 else ("mid" if a <= 20 else ("large" if a <= 30 else "xl"))


def _entry(name, r, m, data, prof):
    w, h = r["size"]
    return {"name": "bank/" + name, "file": "maps/bank/%s.map26" % name, "w": w, "h": h, "sym": r["sym"],
            "size_class": size_class(w, h), "wall_style": r["wall"], "walls": prof["walls"], "wall_frac": prof["wall_frac"],
            "ti": prof["ti"], "volt": prof["volt"], "ore_blocks": bool(r["blocks"]), "pit": m["pit"],
            "economy": bool(r["economy"]), "sha256": hashlib.sha256(data).hexdigest(), "check": "unchecked"}


def _write_map(name, m):
    data = mc.encode(m)
    with open(os.path.join(BANK_DIR, name + ".map26"), "wb") as f:
        f.write(data)
    with open(os.path.join(ASCII_DIR, name + ".txt"), "w") as f:
        f.write("\n".join(m["ascii"]) + "\n")
    return data, mc.profile(mc.decode(data))


def _write_index(index, split_rule):
    doc = {"generator": "tools/mapgen/gen_bank.py", "gen_seed": GEN_SEED, "split_rule": split_rule, "maps": index}
    if len(index) > N_MAPS:
        doc["gen_seed_ext"] = GEN_SEED_EXT
    with open(os.path.join(BANK_DIR, "index.json"), "w") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
        f.write("\n")


BASE_SPLIT_RULE = "sorted by sha256('florent-bank-split-v1:'+name); first %d are the select group, the rest are fresh" % N_SELECT_GROUP
EXT_SPLIT_RULE = BASE_SPLIT_RULE + "; b060.. extension: five more select maps, the hash-first map (sha256('florent-bank-split-v2:'+name)) of each of five pool-like kinds, see select_kinds() in gen_bank.py"


def build_base():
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
        data, prof = _write_map(name, m)
        index.append(_entry(name, r, m, data, prof))
    # the select bundle: first N by a hash rule that does not look at content (same idea as harness/pool_split.json)
    order = sorted(index, key=lambda e: hashlib.sha256(("florent-bank-split-v1:" + e["name"]).encode()).hexdigest())
    sel = {e["name"] for e in order[:N_SELECT_GROUP]}
    for e in index:
        e["group"] = "select" if e["name"] in sel else "fresh"
    index.sort(key=lambda e: e["name"])
    _write_index(index, BASE_SPLIT_RULE)
    print(len(index), "maps written to", BANK_DIR)
    return index


XL_SIZES = [(32, 32), (34, 22), (36, 24), (38, 24), (40, 30), (44, 28), (32, 24), (48, 32), (36, 36), (31, 31), (33, 33), (31, 25),
            (40, 40), (42, 26), (35, 27), (46, 30)]
XL_PIT_SIZES = [(32, 24), (34, 22), (36, 24), (38, 24), (40, 30), (44, 28), (32, 32), (36, 36)]      # stored, even in the pit axis
LARGE_EXT = SIZES_LARGE + [(22, 18), (26, 20), (28, 24), (24, 18), (30, 24), (26, 24), (30, 28), (23, 23), (25, 25), (27, 27)]
SYM_W = (("rot", 50), ("mx", 30), ("my", 20))
WALL_W_WHOLE = (("none", 6), ("sparse", 30), ("medium", 24), ("dense", 20), ("heavy", 20))
WALL_W_PIT = (("none", 40), ("sparse", 30), ("medium", 20), ("dense", 10))
N_XL_WHOLE, N_XL_ECO, N_PIT_ECO, N_PIT_STD = 38, 10, 32, 10


def _wchoice(rng, pairs):
    return rng.choices([a for a, _ in pairs], [b for _, b in pairs])[0]


def ext_recipes(rng, n):
    """n recipes of the extension, order shuffled. See the module docstring for the shares."""
    rec = []
    n_pit = N_XL_ECO + N_PIT_ECO + N_PIT_STD
    n_whole = n - N_XL_WHOLE - n_pit
    for i in range(N_XL_WHOLE):
        rec.append(dict(size=rng.choice(XL_SIZES), sym=_wchoice(rng, SYM_W), pit=None, economy=False,
                        wall=_wchoice(rng, WALL_W_WHOLE), ore_frac=rng.choice([0.035, 0.045, 0.055, 0.07]), blocks=rng.random() < 0.2))
    for i in range(N_XL_ECO + N_PIT_ECO + N_PIT_STD):
        xl, eco = i < N_XL_ECO, i < N_XL_ECO + N_PIT_ECO
        sym = _wchoice(rng, SYM_W)
        axis = "y" if sym == "my" else "x"
        pool = XL_PIT_SIZES if xl else [s for s in SIZES_MID + LARGE_EXT]
        size = rng.choice([s for s in pool if (s[1] if axis == "y" else s[0]) % 2 == 0 and max(s) <= (48 if xl else 30)])
        width = rng.choice([4, 4, 6, 6, 3, 5]) if eco else rng.choice([1, 2, 4, 6])
        rec.append(dict(size=size, sym=sym, pit=dict(width=width, axis=axis), economy=eco, wall=_wchoice(rng, WALL_W_PIT),
                        ore_frac=rng.choice([0.05, 0.06, 0.08, 0.11]) if eco else rng.choice([0.04, 0.055, 0.07]), blocks=rng.random() < 0.3))
    n_small, n_mid = round(n_whole * 0.08), round(n_whole * 0.22)
    for i in range(n_whole):
        pool = SIZES_SMALL if i < n_small else (SIZES_MID if i < n_small + n_mid else LARGE_EXT)
        rec.append(dict(size=rng.choice(pool), sym=_wchoice(rng, SYM_W), pit=None, economy=False, wall=_wchoice(rng, WALL_W_WHOLE),
                        ore_frac=rng.choice([0.035, 0.04, 0.05, 0.06]), blocks=rng.random() < 0.2))
    rng.shuffle(rec)
    return rec


def select_kinds():
    """Five kinds that mimic the pool's: a heavy-wall xl board (dovre, lofoten), an xl economy island (inari), a large mx board with
    walls (tjorn), a large open rot board (hallands, samso), a large mx economy island (oresund). Each: (label, predicate)."""
    return [("xl_heavy", lambda e: e["size_class"] == "xl" and not e["pit"] and e["wall_style"] == "heavy"),
            ("xl_eco_island", lambda e: e["size_class"] == "xl" and e["pit"] and e["economy"]),
            ("large_mx_walls", lambda e: e["size_class"] == "large" and not e["pit"] and e["sym"] == "mx" and e["wall_style"] in ("medium", "dense")),
            ("large_rot_open", lambda e: e["size_class"] == "large" and not e["pit"] and e["sym"] == "rot" and e["wall_style"] in ("none", "sparse")),
            ("large_mx_eco_island", lambda e: e["size_class"] == "large" and e["pit"] and e["economy"] and e["sym"] == "mx")]


def extend(index):
    rng = random.Random(GEN_SEED_EXT)
    recs = ext_recipes(rng, N_TOTAL - len(index))
    new, names = [], {e["name"] for e in index}
    for j, r in enumerate(recs):
        k = len(index) + j
        m = None
        for wall in (r["wall"], "dense", "medium"):       # a recipe that cannot be drawn (walls cut the ore off) gets lighter walls
            r["wall"] = wall
            for _ in range(500):
                m = make(rng, r)
                if m:
                    break
            if m:
                break
        if not m:
            raise SystemExit("could not make extension recipe %d %r" % (k, r))
        w, h = r["size"]
        eff = max(w + (r["pit"]["width"] if r["pit"] and r["pit"]["axis"] == "x" else 0), h + (r["pit"]["width"] if r["pit"] and r["pit"]["axis"] == "y" else 0))
        assert eff < 64, (k, r)
        name = "b%03d_%s_%dx%d%s" % (k, r["sym"], w, h, "_isl" if r["pit"] else "")
        assert name not in names
        names.add(name)
        data, prof = _write_map(name, m)
        e = _entry(name, r, m, data, prof)
        e["group"] = "fresh"
        new.append(e)
    key = lambda e: hashlib.sha256(("florent-bank-split-v2:" + e["name"]).encode()).hexdigest()   # noqa: E731
    for label, pred in select_kinds():
        cands = sorted((e for e in new if pred(e)), key=key)
        if not cands:
            raise SystemExit("no map of kind %s" % label)
        cands[0]["group"] = "select"
    index = index + new
    _write_index(index, EXT_SPLIT_RULE)
    print(len(new), "maps added;", len(index), "in the bank")
    return index


def main():
    idx_path = os.path.join(BANK_DIR, "index.json")
    if os.path.exists(idx_path):
        index = json.load(open(idx_path, encoding="utf-8"))["maps"]
    else:
        index = build_base()
    if len(index) >= N_TOTAL:
        print("bank has %d maps; nothing to do" % len(index))
        return
    if len(index) != N_MAPS:
        raise SystemExit("index has %d maps; expected %d (to extend) or >= %d" % (len(index), N_MAPS, N_TOTAL))
    os.makedirs(ASCII_DIR, exist_ok=True)
    extend(index)


if __name__ == "__main__":
    main()
