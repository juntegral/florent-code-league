"""mgraph (v131, docs/build-v131-movegraph-2026-12-02.md): the movement graph of the 15 rotation maps as table lookups.

User idea (docs/RULINGS.md 2026-12-02 00:3x UTC): all standable tiles joined into one graph, every edge with its cost -
a step to a cardinal neighbour = 1 round; a launcher hop ("콩콩이") = 2 rounds (build, then the throw the next round;
a launcher does not act the round it is built, R-LAU-06) and one launcher's Ti (floor(20 x scale)); throw r^2 26 from the
launcher, over walls (local probe 2026-12-02: 22 of 22 over-wall tiles legal) and over a pit of width <= 2.
tools/movegraph.py computes offline, per map and per source (c0 / c1 = the spawn ring of the map file's core 0 / 1,
o<i> = ore clusters, k<i> = choke tiles), the fewest rounds R(src, tile, k) with at most k = 0..K hops; the tables are
mgraph_d_<map>.py (zlib + base64), decoded on the first query of a unit (one map, < 1 ms) and then O(1) per query.

R counts rounds from a builder standing on the source able to act: a builder born on round s is first seen on the tile
at round s + R (TF sognefjord: born r0 (31,11), thrown onto (25,11) at r2 = 0 + 2).

  name_for(ct, core_xy)                   the map name from (width, height, our core's top-left) (mapid tables), or None
  core_src(name, core_xy)                 "c0" / "c1": the source of the core at core_xy (top-left), None when unknown
  other_src(src)                          the other core's source
  reach(name, src, tile, hops=0)          rounds (int) or None (unreachable within that hop budget / unknown map);
                                          hops 0..K = at most that many hops, hops > K (ANY) = any number of hops
  hops_used(name, src, tile, hops)        the fewest hops j <= hops that give reach(..., hops)
  ti(name, src, tile, hops, scale)        the Ti of that route: hops_used x floor(20 x scale)
  pareto(name, src, tile, scale)          [(rounds, Ti), ...] the non-dominated routes with 0..K hops
  reach_w(name, src, tile, lam, scale)    (weighted cost, rounds, hops) of the route minimising rounds + hops x price /
                                          lam (lam = Ti a round is worth; "early" / "mid" / "late" = LAM, derived). For
                                          a LAM value at the opening price (24 Ti) it is the offline Dijkstra's plane
                                          (any number of hops); else min over k <= K of R_k + k x price / lam (exact
                                          for routes of at most K hops: a linear weight's optimum lies on the front)
  first(name, tile, our_src, en_src, en_hops=K, our_hops=0, our_t0=0, en_t0=0)
                                          (who, margin): who = "us" / "enemy" / "tie" / None, margin = enemy arrival -
                                          our arrival in rounds (our_t0 / en_t0 = the round each starts acting)
  reach_rt(mem, name, src, tile, box)     the walk layer corrected for the buildings mem knows: the table value when a
                                          shortest descent from the tile is free of blocking buildings, else the best
                                          (table value of v + windowed walk v -> tile) over the Chebyshev-box BFS
                                          around the tile (foetrack._dist's blocking rule)
Bot-facing (a unit's ct and its core's top-left):
  ctx(ct, core_xy)                        (map name, our source, enemy source) or None
  enemy_round(ct, core_xy, tile, hops=ANY, born=0)
                                          T_e: the earliest round an enemy builder born at `born` stands on tile,
                                          counting launchers (hops ANY) or walking only (hops 0)
  race_first(ct, core_xy, tile, my_eta, en_hops=ANY, build=1)
                                          (ok, margin): can my build on tile stand before the enemy can land there
  hop1(f, t)                              rounds from f to t with at most one hop (closed form, walls ignored: a lower
                                          bound), the drop-in for an intruder's Manhattan distance (guard.zone dE with
                                          mgraph.te on)
Tiles are (x, y) in engine coordinates (the pit's columns included). Nothing here changes any behaviour by itself."""
import binascii
import zlib

import mgraph_data as _I

K = _I.K
HOP_ROUNDS = _I.HOP_ROUNDS
LAUNCHER_BASE = _I.LAUNCHER_BASE
UNREACH = 255
# lam (Ti a round is worth) by game phase: the median income per round (titanium_collected slope + the passive 2.5) of 18
# team-games (9 server games v TF on sognefjord / samso / tjorn), windows r0-50 / r50-200 / r200-600
# (experiments/2026-12-02-v131-movegraph/lam.py; docs/build-v131-movegraph-2026-12-02.md 2.3)
LAM = dict(zip(_I.LAM_NAMES, _I.LAMS))     # {"early": 4.3, "mid": 8.0, "late": 11.4}
ANY = 99                # a hop budget above K: any number of hops (plane K + 1)
OPEN_SCALE = 1.2        # one builder spawned (+20%): launcher 24 Ti (local probe 2026-12-02: scale 120.0, cost 24)

_T = {}                 # name -> (W, H, {src: offset}, table bytes)
_NAME = [None, None]    # (key, name) of name_for's last answer


def _blob(name):
    if name == "aland":
        from mgraph_d_aland import B64
    elif name == "andoya":
        from mgraph_d_andoya import B64
    elif name == "dovre":
        from mgraph_d_dovre import B64
    elif name == "fano":
        from mgraph_d_fano import B64
    elif name == "gotland":
        from mgraph_d_gotland import B64
    elif name == "hallands":
        from mgraph_d_hallands import B64
    elif name == "heimaey":
        from mgraph_d_heimaey import B64
    elif name == "inari":
        from mgraph_d_inari import B64
    elif name == "lofoten":
        from mgraph_d_lofoten import B64
    elif name == "oresund":
        from mgraph_d_oresund import B64
    elif name == "samso":
        from mgraph_d_samso import B64
    elif name == "senja":
        from mgraph_d_senja import B64
    elif name == "sognefjord":
        from mgraph_d_sognefjord import B64
    elif name == "tjorn":
        from mgraph_d_tjorn import B64
    elif name == "varanger":
        from mgraph_d_varanger import B64
    else:
        return None
    return B64


def _load(name):
    t = _T.get(name)
    if t is not None or name in _T:
        return t
    info = _I.MAPS.get(name)
    b64 = _blob(name) if info is not None else None
    if b64 is None:
        _T[name] = None
        return None
    W, H = info[0], info[1]
    n = W * H
    data = zlib.decompress(binascii.a2b_base64(b64))
    offs = {}
    for i, (s, _) in enumerate(info[4]):
        offs[s] = i * (K + 2 + 2 * len(_I.LAMS)) * n
    t = (W, H, offs, data)
    _T[name] = t
    return t


def name_for(ct, core_xy):
    """The rotation map's name from (width, height, our core's top-left), via mapid's tables; None when unknown."""
    key = (ct.get_map_width(), ct.get_map_height(), core_xy[0], core_xy[1])
    if _NAME[0] == key:
        return _NAME[1]
    from mapid import name_of
    nm = name_of(ct, key)
    _NAME[0], _NAME[1] = key, nm
    return nm


def core_src(name, core_xy):
    info = _I.MAPS.get(name)
    if info is None:
        return None
    for i, c in enumerate(info[3]):
        if tuple(c) == tuple(core_xy):
            return "c%d" % i
    return None


def other_src(src):
    return {"c0": "c1", "c1": "c0"}.get(src)


def sources(name):
    info = _I.MAPS.get(name)
    return tuple(s for s, _ in info[4]) if info else ()


def source_tiles(name, src):
    """The (x, y) tiles of a source (its start set)."""
    info = _I.MAPS.get(name)
    if info is None:
        return ()
    W = info[0]
    for s, ts in info[4]:
        if s == src:
            return tuple((v % W, v // W) for v in ts)
    return ()


def reach(name, src, tile, hops=0):
    t = _load(name)
    if t is None:
        return None
    W, H, offs, data = t
    o = offs.get(src)
    x, y = tile
    if o is None or not (0 <= x < W and 0 <= y < H):
        return None
    k = K + 1 if hops > K else (0 if hops < 0 else hops)
    v = data[o + k * W * H + y * W + x]
    return None if v == UNREACH else v


def hops_used(name, src, tile, hops=K):
    r = reach(name, src, tile, hops)
    if r is None:
        return None
    if hops > K:
        if reach(name, src, tile, K) == r:
            hops = K
        else:
            return None     # more than K hops: the count is not stored
    j = hops
    while j > 0 and reach(name, src, tile, j - 1) == r:
        j -= 1
    return j


def price(scale=OPEN_SCALE):
    return int(LAUNCHER_BASE * scale)


def ti(name, src, tile, hops=K, scale=OPEN_SCALE):
    j = hops_used(name, src, tile, hops)
    return None if j is None else j * price(scale)


def pareto(name, src, tile, scale=OPEN_SCALE):
    out = []
    best = None
    for k in range(K + 1):
        r = reach(name, src, tile, k)
        if r is not None and (best is None or r < best):
            best = r
            out.append((r, k * price(scale)))
    return out


def reach_w(name, src, tile, lam, scale=OPEN_SCALE):
    """(weighted cost, rounds, hops) of the route minimising rounds + Ti / lam, None when unreachable."""
    if isinstance(lam, str):
        lam = LAM[lam]
    p = price(scale)
    if p == _I.PRICE and lam in _I.LAMS:
        t = _load(name)
        if t is None:
            return None
        W, H, offs, data = t
        o = offs.get(src)
        x, y = tile
        if o is None or not (0 <= x < W and 0 <= y < H):
            return None
        n = W * H
        pl = K + 2 + 2 * _I.LAMS.index(lam)
        r = data[o + pl * n + y * W + x]
        if r == UNREACH:
            return None
        k = data[o + (pl + 1) * n + y * W + x]
        return (r + k * p / lam, r, k)
    best = None
    for k in range(K + 1):
        r = reach(name, src, tile, k)
        if r is None:
            continue
        w = r + k * p / lam
        if best is None or w < best[0] - 1e-9:
            best = (w, r, k)
    return best


def first(name, tile, our_src, en_src, en_hops=K, our_hops=0, our_t0=0, en_t0=0):
    a = reach(name, our_src, tile, our_hops)
    e = reach(name, en_src, tile, en_hops)
    if a is None and e is None:
        return None, None
    if e is None:
        return "us", None
    if a is None:
        return "enemy", None
    m = (en_t0 + e) - (our_t0 + a)
    return ("us" if m > 0 else "enemy" if m < 0 else "tie"), m


def hop1(f, t):
    """Rounds for a builder on f (able to act) to stand on t walking, or with one hop on the way out (a launcher on a
    cardinal neighbour of f, thrown, then walking): min(|f - t|_1, 2 + the walk from the throw disc to t), walls and
    pits ignored (a lower bound; the drop-in for the Manhattan distance of an intruder in guard.zone's dE)."""
    dx0, dy0 = t[0] - f[0], t[1] - f[1]
    m = (dx0 if dx0 >= 0 else -dx0) + (dy0 if dy0 >= 0 else -dy0)
    if m <= 2:
        return m
    best = m
    n = _I.DISC1_N
    d1 = _I.DISC1
    for ax, ay in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        dx, dy = dx0 - ax, dy0 - ay
        dx = -dx if dx < 0 else dx
        dy = -dy if dy < 0 else dy
        ex = 0
        if dx >= n:                 # the disc lies within |x| <= 5: beyond the table, step straight to its edge
            ex, dx = dx - n + 1, n - 1
        if dy >= n:
            ex, dy = ex + dy - n + 1, n - 1
        v = 2 + ex + d1[dy * n + dx]
        if v < best:
            best = v
    return best


_CTX = [None, None]     # (key, (name, our source, enemy source)) of ctx's last answer


def ctx(ct, core_xy):
    """(map name, our source, the enemy's source) for my core's top-left, or None off the rotation maps."""
    key = (ct.get_map_width(), ct.get_map_height(), core_xy[0], core_xy[1])
    if _CTX[0] == key:
        return _CTX[1]
    nm = name_for(ct, core_xy)
    s = core_src(nm, core_xy) if nm is not None else None
    out = (nm, s, other_src(s)) if s is not None else None
    _CTX[0], _CTX[1] = key, out
    return out


def enemy_round(ct, core_xy, tile, hops=ANY, born=0):
    """The earliest round an enemy builder born on round `born` beside its core stands on tile (the T_e of a tile
    counting launchers: with hops = ANY any number of hops; hops = 0 walking only); None off the rotation maps or when
    it cannot get there."""
    c = ctx(ct, core_xy)
    if c is None:
        return None
    r = reach(c[0], c[2], tile, hops)
    return None if r is None else born + r


def race_first(ct, core_xy, tile, my_eta, en_hops=ANY, build=1, en_born=0):
    """(ok, margin) for "can I build on tile before an enemy builder can stand on it, counting launchers?": my_eta = the
    round I stand beside the tile (the caller's own walk), build = rounds my build takes, so my building stands from
    round my_eta + build; margin = enemy round - (my_eta + build); ok when margin > 0 (built in a round before the
    enemy's first possible round there; the same round depends on turn order = spawn order, read in the enemy's
    favour). (None, None) off the rotation maps; (True, None) when the enemy cannot get there at all."""
    e = enemy_round(ct, core_xy, tile, en_hops, en_born)
    if e is None:
        return (None, None) if ctx(ct, core_xy) is None else (True, None)
    m = e - (my_eta + build)
    return m > 0, m


def _blocks(mem, v):
    e = mem.env[v]
    if e == 2 or e == 5:
        return True
    k = mem.bkind[v]
    return bool(k) and k != 2 and k != 3 and k != 7      # conveyor, splitter, mine: walkable (foetrack._dist + mines)


def reach_rt(mem, name, src, tile, box=6):
    """The walk layer with the buildings mem knows (module doc). None when the table has no value."""
    t = _load(name)
    if t is None:
        return None
    W, H, offs, data = t
    o = offs.get(src)
    if o is None or W != mem.W:
        return None
    x, y = tile
    v = y * W + x
    d = data[o + v]
    if d == UNREACH:
        return None
    # one shortest descent, preferring free tiles
    cur, dc = v, d
    clear = not _blocks(mem, v)
    while clear and dc > 0:
        cx, cy = cur % W, cur // W
        nxt = -1
        for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
            if 0 <= nx < W and 0 <= ny < H:
                u = ny * W + nx
                if data[o + u] == dc - 1 and not _blocks(mem, u):
                    nxt = u
                    break
        if nxt < 0:
            clear = False
            break
        cur, dc = nxt, dc - 1
    if clear:
        return d
    # windowed BFS from the tile over free tiles; leave the window through the table
    best = None
    dist = {v: 0}
    q = [v]
    i = 0
    while i < len(q):
        u = q[i]
        i += 1
        du = dist[u]
        tu = data[o + u]
        if tu != UNREACH and not _blocks(mem, u) and (best is None or tu + du < best):
            best = tu + du
        ux, uy = u % W, u // W
        for nx, ny in ((ux + 1, uy), (ux - 1, uy), (ux, uy + 1), (ux, uy - 1)):
            if nx < 0 or ny < 0 or nx >= W or ny >= H or abs(nx - x) > box or abs(ny - y) > box:
                continue
            w = ny * W + nx
            if w in dist or _blocks(mem, w):
                continue
            dist[w] = du + 1
            q.append(w)
    return best
