"""Template board (거푸집, RULINGS 2026-12-03): the map as one number per tile, a property table per number, the exact
shapes every piece acts on, and small helpers to list candidate tiles, count what a shape covers and rank candidates
lexicographically. The bot (role code, later) and offline tools (tools/tmpl/board.py) call the same functions.

Codes on the board (one byte per tile, index i = y*W + x):
  0          empty tile, seen
  1..4       wall, titanium ore, voltium ore, pit (void)
  11..20     own building:   10 + kind (kind codes as const.py K_*: 1 core .. 10 launcher)
  31..40     enemy building: 30 + kind
  255        not seen yet (unknown is never treated as empty)
Builder bots stand on tiles that may also hold a conveyor, splitter or mine, so they are a second layer (BOT_OWN,
BOT_ENEMY) instead of a code. Ore under a harvester stays in Mem.env; the board shows the harvester.

Shapes: rays and the spike/launcher sets were dumped from the engine (ct.get_attackable_tiles_from, fcode 2.6.0) into
tools/tmpl/engine_shapes.json; tools/tmpl/check_shapes.py checks that the formulas below give the same tiles.
Unit numbers come from fcode GameConstants via PROP below (offline tools pass them in the same way).
No map data, no role scoring here: what a role counts as a gain is decided later (user, 2026-12-03)."""
# kind codes (const.py K_*) kept here so offline tools import this file without fcode; mem.py asserts they match
K_CORE, K_CONV, K_SPLIT, K_HARV, K_BAR, K_MINE, K_SPIKE, K_SENT, K_GUN, K_LAU = range(1, 11)
E_UNK, E_EMPTY, E_WALL, E_TI, E_VOLT, E_VOID = 0, 1, 2, 3, 4, 5

C_EMPTY, C_WALL, C_TI, C_VOLT, C_PIT = 0, 1, 2, 3, 4
OWN, ENEMY = 10, 30
C_UNK = 255
BOT_OWN, BOT_ENEMY = 1, 2
ENV_TO_CODE = {E_EMPTY: C_EMPTY, E_WALL: C_WALL, E_TI: C_TI, E_VOLT: C_VOLT, E_VOID: C_PIT}

NAME = {K_CORE: "core", K_CONV: "conveyor", K_SPLIT: "splitter", K_HARV: "harvester", K_BAR: "barrier",
        K_MINE: "mine", K_SPIKE: "spike", K_SENT: "sentinel", K_GUN: "gunner", K_LAU: "launcher"}
LETTER = {K_CORE: "C", K_CONV: "V", K_SPLIT: "Y", K_HARV: "H", K_BAR: "B", K_MINE: "M", K_SPIKE: "S",
          K_SENT: "T", K_GUN: "G", K_LAU: "L"}

# property per building kind: (hp, base cost, cost scale % per build, vision r2, attack r2, blocks bots, blocks LOS)
# hp/cost/vision/attack: fcode GameConstants; scale %, blocks: docs/florent-docs.md:1700-1712, 1376.
# core: no cost; spike attack r2 2 = its 8 neighbours. Blocks LOS is recorded as the docs give it (barrier only).
PROP = {
    K_CORE: (500, 0, 0, 36, 8, True, False),
    K_CONV: (20, 3, 1, 0, 0, False, False),
    K_SPLIT: (20, 6, 1, 0, 0, False, False),
    K_HARV: (30, 20, 5, 0, 0, True, False),
    K_BAR: (30, 3, 1, 0, 0, True, True),
    K_MINE: (5, 6, 1, 0, 0, False, False),
    K_SPIKE: (40, 20, 10, 8, 2, True, False),
    K_SENT: (40, 30, 20, 32, 32, True, False),
    K_GUN: (25, 20, 20, 13, 13, True, False),
    K_LAU: (30, 20, 10, 26, 26, True, False),
}
P_HP, P_COST, P_SCALE, P_VIS, P_ATK, P_BLOCK, P_LOS = range(7)
BUILDER_VIS = 20

D8 = ((0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1))   # N NE E SE S SW W NW (const.D8)


def disc(r2, center=True):
    """Offsets (dx, dy) with dx*dx + dy*dy <= r2."""
    d = int(r2 ** 0.5)
    return tuple((dx, dy) for dy in range(-d, d + 1) for dx in range(-d, d + 1)
                 if dx * dx + dy * dy <= r2 and (center or dx or dy))


def ray(r2, d8):
    """A gunner/sentinel line: k*(dx, dy) for k = 1, 2, ... while inside r2 (engine dump, check_shapes.py)."""
    dx, dy = D8[d8]
    out, k = [], 1
    while k * k * (dx * dx + dy * dy) <= r2:
        out.append((k * dx, k * dy))
        k += 1
    return tuple(out)


VISION = {r2: disc(r2) for r2 in (8, 13, 20, 26, 32, 36)}
SPIKE8 = disc(2, center=False)                                       # 8 neighbours
LAUNCH = disc(PROP[K_LAU][P_ATK], center=False)                      # 88 tiles
RAY = {K_GUN: tuple(ray(PROP[K_GUN][P_ATK], d) for d in range(8)),
       K_SENT: tuple(ray(PROP[K_SENT][P_ATK], d) for d in range(8))}
ORTHO = ((0, -1), (1, 0), (0, 1), (-1, 0))                           # builder build/attack/heal reach


def code_of(env, bk, bt, i):
    e = env[i]
    if e == E_UNK:
        return C_UNK
    k = bk[i]
    if k:
        return (OWN if bt[i] == 1 else ENEMY) + k
    return ENV_TO_CODE.get(e, C_EMPTY)


def board(m):
    """Code board from a Mem (or any object with W, H, env, bk, bt)."""
    env, bk, bt = m.env, m.bk, m.bt
    return bytearray(code_of(env, bk, bt, i) for i in range(m.W * m.H))


def bots(m):
    """Builder layer: tile -> BOT_OWN / BOT_ENEMY (Mem.obot, Mem.ebot; the caller adds itself)."""
    out = {i: BOT_OWN for i in m.obot}
    for i in m.ebot:
        out[i] = BOT_ENEMY
    return out


def kind(c):
    """Building kind of a code (0 for terrain, empty, unknown)."""
    if OWN < c <= OWN + 10:
        return c - OWN
    if ENEMY < c <= ENEMY + 10:
        return c - ENEMY
    return 0


def team(c):
    return 1 if OWN < c <= OWN + 10 else 2 if ENEMY < c <= ENEMY + 10 else 0


def passable(c):
    """A builder can stand here: empty, ore, conveyor, splitter, mine (either team; an enemy mine is hidden from us)."""
    if c == C_EMPTY or c == C_TI or c == C_VOLT:
        return True
    k = kind(c)
    return k == K_CONV or k == K_SPLIT or k == K_MINE


def build_ok(c, k):
    """Kind k may be built on a tile of code c (harvester only on ore, every other building only on empty)."""
    if k == K_HARV:
        return c == C_TI or c == C_VOLT
    return c == C_EMPTY


def tiles(W, H, i, offs):
    """Tile indices of offsets around tile i that are on the map."""
    x, y = i % W, i // W
    out = []
    for dx, dy in offs:
        a, b = x + dx, y + dy
        if 0 <= a < W and 0 <= b < H:
            out.append(b * W + a)
    return out


def count(bd, W, H, i, offs, codes):
    """How many tiles of the shape around i hold one of the codes."""
    n = 0
    for j in tiles(W, H, i, offs):
        if bd[j] in codes:
            n += 1
    return n


def unknown(bd, W, H, i, offs):
    return count(bd, W, H, i, offs, (C_UNK,))


def gunner_hit(bd, layer, W, H, i, d8):
    """The tile a gunner at i facing d8 hits: the first building or builder on its line; a wall stops the line;
    None if nothing is there. An unseen tile stops the answer (returns -1: not known)."""
    x, y = i % W, i // W
    for dx, dy in RAY[K_GUN][d8]:
        a, b = x + dx, y + dy
        if not (0 <= a < W and 0 <= b < H):
            return None
        j = b * W + a
        c = bd[j]
        if c == C_UNK:
            return -1
        if c == C_WALL:
            return None
        if kind(c) or j in layer:
            return j
    return None


def line(W, H, i, k, d8):
    """Tiles a sentinel (k = K_SENT) or the gunner ray (k = K_GUN, ignoring blocks) covers from i facing d8."""
    return tiles(W, H, i, RAY[k][d8])


def launch_ok(bd, layer, W, H, i, j, pit=None):
    """A launcher at i can throw a bot to j: j within r2 26, passable, no builder on it. pit = (axis, at, width) from
    ct.get_pit(); a throw across a pit wider than 2 tiles is legal but the bot falls, so it is refused here."""
    x, y, a, b = i % W, i // W, j % W, j // W
    if (a - x) ** 2 + (b - y) ** 2 > PROP[K_LAU][P_ATK] or i == j:
        return False
    if not passable(bd[j]) or j in layer:
        return False
    if pit is not None and pit[2] > 2:
        p0, p1 = pit[1], pit[1] + pit[2] - 1
        s, t = (x, a) if pit[0] == "x" else (y, b)
        if (s < p0 and t > p1) or (t < p0 and s > p1):
            return False
    return True


def candidates(W, H, i, r2, ok):
    """Tiles j within r2 of i (i included) with ok(j)."""
    return [j for j in tiles(W, H, i, VISION[r2] if r2 in VISION else disc(r2)) if ok(j)]


def rank(cands, keys):
    """Candidates sorted best first by the tuple of key(j) for key in keys (each key: bigger is better).
    Lexicographic: the first key decides, the next only breaks ties (user: vision -> coverage -> facing -> HP -> cost,
    with signs set by the role)."""
    return sorted(cands, key=lambda j: tuple(k(j) for k in keys), reverse=True)


def text(bd, W, H, layer=None, marks=None):
    """Board as text, one char per tile: . empty  # wall  * Ti ore  + V ore  _ pit  ? unknown  building letter
    (LETTER: own upper case, enemy lower case)  o / x own / enemy builder  marks: tile -> char."""
    out = []
    for y in range(H):
        row = []
        for x in range(W):
            j = y * W + x
            c = bd[j]
            if marks and j in marks:
                ch = marks[j]
            elif layer and j in layer:
                ch = "o" if layer[j] == BOT_OWN else "x"
            elif c == C_UNK:
                ch = "?"
            elif c == C_EMPTY:
                ch = "."
            elif c == C_WALL:
                ch = "#"
            elif c == C_TI:
                ch = "*"
            elif c == C_VOLT:
                ch = "+"
            elif c == C_PIT:
                ch = "_"
            else:
                ch = LETTER[kind(c)]
                ch = ch.upper() if team(c) == 1 else ch.lower()
            row.append(ch)
        out.append("".join(row))
    return "\n".join(out)
