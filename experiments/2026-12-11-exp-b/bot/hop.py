"""Launcher hops: a movement graph with walking steps and launcher throws (docs/build-v16-2026-12-02.md 10 "nav").

Rules used (docs/florent-docs.md):
  launcher 20 Ti x scale, +10% scale while it stands, HP 30 (1100, 1334); a builder builds only on an orthogonal
  neighbour (1774); the launcher picks up a builder of either team from its 8 neighbours (r^2 2) and throws it to any
  bot-passable tile within r^2 26 of the launcher, reload 1 (1100, R-LAU-02/04/05); over a pit of at most 2 tiles
  (833-837, 1104); a bot thrown onto an enemy mine sets it off (1104, 1280).
  A launcher does not run the round it is built (R-LAU-06); units run in spawn order, so the builder that built it acts
  before it the next round and must stay beside it (R-LAU-06); a launcher can self_destruct() in the turn it throws and
  the scale drops at once (docs/build-v109-raider-tempo-2026-12-01.md 1, TF's cadence: build, thrown, launcher gone).
  Vision: builder r^2 20 (950); a landing opens about 60 new tiles of vision, so a hop also scouts.

Edges (cost in rounds, Ti):
  walk   u -> v   cardinal neighbour, open by nav.open_tile                          (1, 0)
  hop    u -> T   build a launcher on a cardinal neighbour L of u (empty, not ore), thrown next round to a tile T with
                  |L - T|^2 <= 26                                                     (2, price)
  ride   u -> T   a friendly launcher already stands within Chebyshev 1 of u          (1, 0)
Rounds per hop: 2 for up to 1 + sqrt(26) ~ 6.1 tiles (Manhattan up to 8: L one step ahead, T at (4, 3) from L); walking
the same takes 6-8 rounds, more around walls.

Talking to the launcher: the store has no free slot (docs/build-v16-2026-12-02.md 7), so the hop request lives in the
free bits 13-31 of slot 2 (enemy core word): valid(1) <<13 | x(6) <<14 | y(6) <<20 | builder id % 64 (6) <<26. The
builder writes it the round it builds (seen by the launcher the next round, R-STORE-03) and every round it waits; the
launcher throws only the neighbour builder with that id tag, then destroys itself. comms.put_ecore keeps these bits.
"""
from const import (CD, E_TI, E_UNK, E_VOID, E_VOLT, E_WALL, K_CONV, K_LAU, K_MINE, K_NONE, S_ECORE, T_OWN)
import nav

INF = nav.INF
THROW = 26           # launcher throw radius^2 (florent-docs.md 1100)
VIS = 20             # builder vision radius^2 (florent-docs.md 950)
DISK = [(dx, dy) for dx in range(-5, 6) for dy in range(-5, 6) if dx * dx + dy * dy <= THROW]
VDISK = [(dx, dy) for dx in range(-4, 5) for dy in range(-4, 5) if dx * dx + dy * dy <= VIS]
GAIN = 3             # a hop must reach the goal at least this many rounds before walking does
WAIT_MAX = 3         # rounds a builder waits beside its launcher before it gives the hop up
REQ_MASK = 0xFFFFE000


# ---------------------------------------------------------------- the request word (slot 2, bits 13-31)
def put_request(ct, board, tile, W):
    old = board.writes.get(S_ECORE, board.words[S_ECORE])
    x, y = tile % W, tile // W
    v = (old & 0x1FFF) | (1 << 13) | ((x & 63) << 14) | ((y & 63) << 20) | ((ct.get_id() & 63) << 26)
    board.put(ct, S_ECORE, v)


def clear_request(ct, board):
    old = board.writes.get(S_ECORE, board.words[S_ECORE])
    if old & REQ_MASK and ((old >> 26) & 63) == (ct.get_id() & 63):
        board.put(ct, S_ECORE, old & 0x1FFF)


def read_request(word):
    if not (word >> 13) & 1:
        return None
    return (word >> 14) & 63, (word >> 20) & 63, (word >> 26) & 63


# ---------------------------------------------------------------- graph pieces
def launch_ok(mem, L, here):
    """A launcher can go on L: an orthogonal neighbour, empty of buildings and bots, seen, not ore (ore keeps its
    harvester site), not the void."""
    e = mem.env[L]
    if e == E_UNK or e == E_WALL or e == E_VOID or e == E_TI or e == E_VOLT:
        return False
    if mem.bk[L] != K_NONE or L in mem.obot or L in mem.ebot:
        return False
    return True


def land_ok(mem, T, danger):
    """A throw may end on T: not a known wall / void (unseen counts as open: the launcher sees its whole throw range,
    r^2 26, and moves an unpassable target to the nearest tile it can reach, launcher_turn), no bot, not in a known
    spike's reach, not a known enemy building (mines are hidden: an own mine is fine, R-LAU-02). Seen-only landings
    made hops 4-5 tiles long (dev b062 / b082, the builder sees r^2 20 from one tile behind the launcher)."""
    e = mem.env[T] or mem._nf[T]
    if e == E_WALL or e == E_VOID:
        return False
    k = mem.bk[T]
    if not (k == K_NONE or k == K_CONV or k == 3 or (k == K_MINE and mem.bt[T] == T_OWN)):
        return False
    if T in mem.obot or T in mem.ebot:
        return False
    if danger is not None and T in danger:
        return False
    return True


def landings(mem, L, danger):
    W, H = mem.W, mem.H
    lx, ly = L % W, L // W
    out = []
    sx, sy = (-1 if mem.fx else 1), (-1 if mem.fy else 1)   # seat frame order (mem.set_frame): ties go symmetric
    for dx, dy in DISK:
        dx, dy = dx * sx, dy * sy
        x, y = lx + dx, ly + dy
        if 0 <= x < W and 0 <= y < H:
            T = y * W + x
            if land_ok(mem, T, danger):
                out.append(T)
    return out


def pit_ok(mem, a, b):
    """A throw from a to b clears the pit (or crosses none): at most 2 void tiles between (florent-docs.md 833-835)."""
    pit = mem.pit
    if pit is None:
        return True
    axis, at, w = pit
    W = mem.W
    ca, cb = (a % W, b % W) if axis == "x" else (a // W, b // W)
    if (ca < at) == (cb < at) and (ca >= at + w) == (cb >= at + w):
        return True
    return w <= 2


def unseen_around(mem, T):
    """Tiles never seen within a builder's vision of T: what a landing there reveals."""
    W, H = mem.W, mem.H
    tx, ty = T % W, T // W
    env = mem.env
    n = 0
    for dx, dy in VDISK:
        x, y = tx + dx, ty + dy
        if 0 <= x < W and 0 <= y < H and not env[y * W + x]:
            n += 1
    return n


STEP_SEEN = 9        # new tiles one walking step reveals: the leading edge of the r^2 20 disk (9 tiles wide)


def sight_marks(mem):
    """Tiles whose sight is worth double (user 2026-12-02 19:xx: the launcher's main role is vision):
    decisive tiles -- unseen, and the symmetries still standing map them onto seen tiles of different terrain, so seeing
    one settles the map's symmetry (maps are point / line symmetric); predicted enemy pieces -- the images of our own
    harvesters and conveyors under every symmetry still standing, and their neighbours. Cached per round."""
    c = getattr(mem, "_sight", None)
    if c is not None and c[0] == mem.round:
        return c[1]
    env = mem.env
    out = set()
    syms = mem.syms
    if len(syms) > 1:
        for i in range(mem.N):
            if env[i]:
                continue
            vals = set()
            for s in syms:
                e = env[mem.image(i, s)]
                if e:
                    vals.add(e)
            if len(vals) > 1:
                out.add(i)
    own = list(mem.harv) + list(mem.net)
    for s in syms:
        for i in own[:40]:
            j = mem.image(i, s)
            if not env[j]:
                out.add(j)
            for k in mem.nb8(j):
                if not env[k]:
                    out.add(k)
    mem._sight = (mem.round, out)
    return out


def sight_value(mem, T, marks=None):
    """What a landing on T shows, in walking rounds: unseen tiles in vision (marked tiles count twice) / STEP_SEEN."""
    if marks is None:
        marks = sight_marks(mem)
    W, H = mem.W, mem.H
    tx, ty = T % W, T // W
    env = mem.env
    n = 0
    for dx, dy in VDISK:
        x, y = tx + dx, ty + dy
        if 0 <= x < W and 0 <= y < H:
            i = y * W + x
            if not env[i]:
                n += 2 if i in marks else 1
    return n / float(STEP_SEEN)


def _union():
    """Landing offsets from a builder's tile over its 4 launcher spots: (dx, dy) -> card dirs whose launcher reaches it."""
    out = {}
    for d, (lx, ly) in enumerate(CD):
        for dx, dy in DISK:
            out.setdefault((lx + dx, ly + dy), []).append(d)
    return sorted(out.items(), key=lambda kv: -(abs(kv[0][0]) + abs(kv[0][1])))


UNION = _union()
_UNION_F = {}


def union_of(mem):
    """UNION in the seat frame (mem.set_frame): offsets flipped and dirs mapped, same order, so the first of equal hops
    is the symmetric image of the other seat's."""
    key = (mem.fx, mem.fy)
    u = _UNION_F.get(key)
    if u is None:
        sx, sy = (-1 if mem.fx else 1), (-1 if mem.fy else 1)
        u = [((dx * sx, dy * sy), [mem.o4[d] for d in dirs]) for (dx, dy), dirs in UNION]
        _UNION_F[key] = u
    return u


def best_hop(mem, u, D, danger, chain=0, gain=3):
    """Best launcher hop from a builder on u toward the goal field D: (rounds to goal, L, T) or None. Only landings at
    least `gain` walking rounds nearer than u count. chain > 0 also counts up to that many more hops from the landing
    (greedy: the next one from the best landing)."""
    W, H = mem.W, mem.H
    ux, uy = u % W, u // W
    du = D.get(u, INF)
    okL = {}
    best = None
    for (dx, dy), dirs in union_of(mem):
        x, y = ux + dx, uy + dy
        if x < 0 or y < 0 or x >= W or y >= H:
            continue
        T = y * W + x
        dT = D.get(T)
        if dT is None or dT + gain > du or (best is not None and dT >= best[0]):
            continue
        if not land_ok(mem, T, danger):
            continue
        L = None
        for d in dirs:
            if d not in okL:
                lx, ly = ux + CD[d][0], uy + CD[d][1]
                ok = 0 <= lx < W and 0 <= ly < H and launch_ok(mem, ly * W + lx, u)
                okL[d] = ly * W + lx if ok else None
            if okL[d] is not None and okL[d] != T and pit_ok(mem, okL[d], T):
                L = okL[d]
                break
        if L is None:
            continue
        best = (dT, L, T)
    if best is None:
        return None
    eta, nh = 2 + best[0], 1
    if chain > 0 and best[0] > 3:
        nxt = best_hop(mem, best[2], D, danger, chain - 1, gain)
        if nxt is not None and nxt[0] < best[0]:
            eta, nh = 2 + nxt[0], 1 + nxt[3]
    return (eta, best[1], best[2], nh)


def ride(mem, u, D, danger):
    """A friendly launcher already within Chebyshev 1 of u: (rounds, launcher, landing) or None."""
    best = None
    for L in mem.nb8(u):
        if mem.bk[L] == K_LAU and mem.bt[L] == T_OWN:
            for T in landings(mem, L, danger):
                dT = D.get(T)
                if dT is None or T == u or not pit_ok(mem, L, T):
                    continue
                if best is None or 1 + dT < best[0]:
                    best = (1 + dT, L, T)
    return best


# ---------------------------------------------------------------- the route
def income(mem):
    """Team titanium per round as this unit knows it: passive 10 per 4 rounds (florent-docs.md 1384) plus 10 per 4
    rounds for each own harvester it has seen standing (1223)."""
    n = sum(1 for h in mem.harv if h not in mem.broken)
    return 2.5 * (1 + n)


def enemy_launcher_reach(mem):
    """Tiles an enemy launcher picks a builder up from (its 8 neighbours, either team, R-LAU-05) and its own tile: a
    landing there is thrown away again (dev game b088 A vs v75, seed 2: our raider thrown back twice, r9 and r13)."""
    out = set()
    for i, (k, rr) in mem.eturret.items():
        if k == K_LAU:
            out.add(i)
            out.update(mem.nb8(i))
    return out


def route(mem, start, goals, budget, price=None, danger=None, cpu=None, lam=None):
    """Next action toward the nearest goal, walking or hopping, and its ETA in rounds.
    goals: set of tiles. budget: Ti the caller lets the hops spend (0 = walk only). price: launcher cost now.
    lam: Ti worth one round (None: hops are limited by the budget only); with lam a hop costs price / lam rounds more.
    Returns {"act": "move", "dir": d, "eta": n} | {"act": "build", "tile": L, "land": T, "eta": n}
          | {"act": "ride", "tile": L, "land": T, "eta": n} | {"act": "here", "eta": 0} | None (no way known).
    A hop is taken when it reaches the goal at least GAIN rounds sooner than walking (and than walking one step first and
    hopping from there), counting as gained the sight a landing gives beyond two walking steps (sight_value)."""
    if start in goals:
        return {"act": "here", "eta": 0}
    D = nav.goal_field(mem, goals, start, 3000, danger)
    if danger is not None and start not in D and not D:
        D = nav.goal_field(mem, goals, start, 3000, None)
    walk_eta = D.get(start, INF)
    step, sv = None, INF
    for v, d in mem.nb4(start):
        dv = D.get(v)
        if dv is not None and dv < sv and nav.open_tile(mem, v) and v not in mem.obot and v not in mem.ebot:
            step, sv = d, dv
    out = None
    if step is not None:
        out = {"act": "move", "dir": step, "eta": 1 + sv}
    el = enemy_launcher_reach(mem)
    bad = (danger | el) if (danger is not None and el) else (el or danger)
    rd = ride(mem, start, D, bad)
    if rd is not None and rd[0] + GAIN <= (out["eta"] if out else INF):
        out = {"act": "ride", "tile": rd[1], "land": rd[2], "eta": rd[0]}
    if budget and price is not None and budget >= price and (cpu is None or cpu() < 5000):
        hops = int(budget // max(price, 1))
        h = best_hop(mem, start, D, bad, min(hops - 1, 2))
        pay = (lambda hh: hh[0] + hh[3] * price / lam) if lam else (lambda hh: hh[0])
        if h is not None:
            # the landing: nearest to the goal, or up to SIGHT_SLACK rounds farther when it shows more (vision is the
            # launcher's main role, user 2026-12-02 19:xx); the sight beyond what two walking steps show is credited
            T, sight = _scout_pick(mem, h[1], h[2], D, bad)
            eta = h[0] + D.get(T, INF) - D.get(h[2], INF)
            credit = max(0.0, sight - 2.0)
            cost = pay((eta,) + h[1:])
            if cost - credit + GAIN <= (out["eta"] if out else INF):
                # walking one step first and hopping from there is not better
                later = None
                if step is not None and (cpu is None or cpu() < 6500):
                    v = start + CD[step][1] * mem.W + CD[step][0]
                    later = best_hop(mem, v, D, bad, min(hops - 1, 2))
                if later is None or 1 + pay(later) >= pay(h):
                    out = {"act": "build", "tile": h[1], "land": T, "eta": eta, "walk": walk_eta,
                           "sight": round(sight, 1)}
    if out is None and walk_eta >= INF:
        return None
    return out


SIGHT_SLACK = 2      # rounds of arrival a landing may give up for more sight


def _scout_pick(mem, L, T, D, danger):
    """(landing, sight in rounds): among landings from L at most SIGHT_SLACK rounds farther from the goal than T, the one
    maximising sight_value - extra rounds."""
    dT = D.get(T, INF)
    marks = sight_marks(mem)
    best = T
    bs = bsc = sight_value(mem, T, marks)
    for X in landings(mem, L, danger):
        dX = D.get(X)
        if dX is None or dX > dT + SIGHT_SLACK or X == T or not pit_ok(mem, L, X):
            continue
        sx = sight_value(mem, X, marks)
        sc = sx - (dX - dT)
        if sc > bsc:
            best, bs, bsc = X, sx, sc
    return best, bs


# ---------------------------------------------------------------- builder side: one call per turn
def settle(ct, mem, board, here, log=None):
    """A hop in progress (mem._hop = (L, T, round built)): True while the builder still waits beside its launcher (the
    request is re-sent); on landing, or when the launcher never threw, the hop is closed and False is returned."""
    W = mem.W
    r = mem.round
    hp = getattr(mem, "_hop", None)
    if hp is not None:
        L, T, r0 = hp
        if mem.cheb(here, L) > 1 or here == T:
            # thrown (or moved off): the hop is over
            mem._hop = None
            clear_request(ct, board)
            if log is not None:
                log(ct, "HOP.land", mem.xy(here), "want=%d,%d" % mem.xy(T), "rounds=%d" % (r - r0))
        elif mem.bk[L] == K_LAU and mem.bt[L] == T_OWN and r - r0 <= WAIT_MAX:
            put_request(ct, board, T, W)
            return True
        else:
            # the launcher never threw: take it down (free, no cooldown) and walk
            mem._hop = None
            clear_request(ct, board)
            try:
                p = mem.pos(L)
                if mem.bk[L] == K_LAU and mem.bt[L] == T_OWN and ct.can_destroy(p):
                    ct.destroy(p)
            except Exception:
                pass
            if log is not None:
                log(ct, "HOP.giveup", mem.xy(L))
    return False


def step(ct, mem, board, here, goals, budget, danger=None, log=None, lam=None):
    """Carry out route() for a builder: move, build a launcher and ask for the throw, or wait beside the launcher.
    True when the turn was used (moved, built, or waiting for a throw). Hop state lives on mem._hop."""
    from const import CARD
    W = mem.W
    r = mem.round
    if settle(ct, mem, board, here, log):
        return True
    price = None
    if budget:
        try:
            price = ct.get_launcher_cost()
        except Exception:
            price = None
    cpu = getattr(ct, "get_cpu_time_elapsed", None)
    res = route(mem, here, goals, budget, price, danger, cpu, lam)
    mem._hop_res = res          # defense.def_go marks the rounds a hop saves
    if res is None:
        return False
    a = res["act"]
    if a == "here":
        return False
    if a == "move":
        d = CARD[res["dir"]]
        if ct.can_move(d):
            ct.move(d)
            return True
        return False
    if a == "ride":
        put_request(ct, board, res["land"], W)
        mem._hop = (res["tile"], res["land"], r)
        return True
    if a == "build":
        L = res["tile"]
        p = mem.pos(L)
        try:
            ok = ct.can_build_launcher(p)
        except Exception:
            ok = False
        if not ok:
            return False
        ct.build_launcher(p)
        put_request(ct, board, res["land"], W)
        mem._hop = (L, res["land"], r)
        mem._nhops = getattr(mem, "_nhops", 0) + 1
        if log is not None:
            log(ct, "HOP.build", mem.xy(L), "land=%d,%d" % mem.xy(res["land"]), "eta=%d" % res["eta"],
                "walk=%d" % res.get("walk", -1), "price=%d" % (price or 0), "sight=%s" % res.get("sight"))
        return True
    return False


def budget(ct, keep):
    """Ti a builder may spend on hops now: the stock above keep (keep = what the caller must still pay for on arrival)."""
    try:
        return max(0, ct.get_global_resources() - keep)
    except Exception:
        return 0


# ---------------------------------------------------------------- launcher side
_LST = {}


def launcher_turn(ct):
    """Our launcher: throw the neighbour builder that asked (request word, its id tag) to its tile, or the nearest tile
    it can reach, then destroy itself (its +10% scale goes). With no request for 4 of its turns and no enemy beside it,
    it destroys itself too (a hop whose builder died or left). True when the turn was used."""
    from fcode import Position
    me = ct.get_team()
    lid = ct.get_id()
    st = _LST.setdefault(lid, [0])
    st[0] += 1
    p = ct.get_position()
    W, H = ct.get_map_width(), ct.get_map_height()
    try:
        req = read_request(ct.read_store(S_ECORE))
    except Exception:
        req = None
    enemy_near = False
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            if not dx and not dy:
                continue
            q = Position(p.x + dx, p.y + dy)
            if not (0 <= q.x < W and 0 <= q.y < H):
                continue
            try:
                b = ct.get_tile_builder_bot_id(q)
            except Exception:
                continue
            if b is None:
                continue
            if ct.get_team(b) != me:
                enemy_near = True
                continue
            if req is None or (b & 63) != req[2]:
                continue
            t = Position(req[0], req[1])
            tgt = None
            try:
                if ct.can_launch(q, t):
                    tgt = t
            except Exception:
                tgt = None
            if tgt is None:
                bd = None
                for c in ct.get_nearby_tiles(THROW):
                    dd = (c.x - t.x) ** 2 + (c.y - t.y) ** 2
                    if dd > 8 or (bd is not None and dd >= bd):
                        continue
                    try:
                        if ct.can_launch(q, c):
                            tgt, bd = c, dd
                    except Exception:
                        continue
            if tgt is None:
                continue
            ct.launch(q, tgt)
            try:
                sys_log(ct, "HOP.throw", "%d,%d" % (q.x, q.y), "to=%d,%d" % (tgt.x, tgt.y))
                ct.self_destruct()
            except Exception:
                pass
            _LST.pop(lid, None)
            return True
    if not enemy_near and st[0] >= 4:
        try:
            sys_log(ct, "HOP.idle_gone")
            ct.self_destruct()
            _LST.pop(lid, None)
            return True
        except Exception:
            pass
    return False


def sys_log(ct, tag, *a):
    try:
        import log
        log.dl(ct, tag, *a)
    except Exception:
        pass


# ---------------------------------------------------------------- arrival times for "who reaches first"
HOP_REACH = 1.0 + THROW ** 0.5      # one hop moves a builder at most this far (Euclid): L beside it, T within sqrt(26)


def hop_lb(d):
    """Fewest rounds to cover Euclidean distance d with hops (2 rounds each, <= HOP_REACH) and steps (1 round each, <= 1
    tile): a lower bound, walls ignored (throws fly over them)."""
    if d <= 0:
        return 0
    best = int(d + 0.999)
    k = 1
    while 2 * k < best:
        rest = d - HOP_REACH * k
        c = 2 * k + (int(rest + 0.999) if rest > 0 else 0)
        if c < best:
            best = c
        k += 1
    return best


def eta_field(mem, sources, hops=False, limit=3000, danger=None):
    """Rounds for a builder to reach each tile from sources [(tile, start_round_offset)] (or plain tiles: offset 0).
    hops=False: walking only (4-neighbour BFS, exact on what is known). hops=True: also the launcher lower bound
    (hop_lb over the straight distance, a pit wider than 2 cut) -- use it for the enemy, conservatively early.
    Returns dict tile -> rounds (unreached tiles are missing when walking only)."""
    nav.prep(mem)
    src = [(s, 0) if isinstance(s, int) else s for s in sources]
    if hops:
        # the bound costs ~0.25 ms per source on 30x30: reuse it for 8 rounds (terrain is static, buildings move slowly)
        key = (tuple(src), mem.round >> 3, danger is None)
        cache = getattr(mem, "_eta_cache", None)
        if cache is not None and cache[0] == key:
            return cache[1]
        out = _eta_field(mem, src, True, limit, danger)
        mem._eta_cache = (key, out)
        return out
    return _eta_field(mem, src, False, limit, danger)


def _eta_field(mem, src, hops, limit, danger):
    W, H = mem.W, mem.H
    env, nf, bk, bt = mem.env, mem._nf, mem.bk, mem.bt
    from collections import deque
    dist = {}
    for s, t0 in src:
        if s not in dist or t0 < dist[s]:
            dist[s] = t0
    order = sorted(dist.items(), key=lambda kv: kv[1])
    dq = deque()
    # offsets differ: a simple label-correcting BFS (sources are few, offsets small)
    for s, t0 in order:
        dq.append(s)
    n = 0
    while dq and n < limit * 2:
        u = dq.popleft()
        n += 1
        ux, uy = u % W, u // W
        du = dist[u] + 1
        for _d, dx, dy in mem.cd4:
            vx, vy = ux + dx, uy + dy
            if vx < 0 or vy < 0 or vx >= W or vy >= H:
                continue
            v = vy * W + vx
            if v in dist and dist[v] <= du:
                continue
            e = env[v] or nf[v]
            if e == E_WALL or e == E_VOID:
                continue
            k = bk[v]
            if not (k == K_NONE or k == K_CONV or k == 3 or k == K_MINE):
                continue
            if danger is not None and v in danger:
                continue
            dist[v] = du
            dq.append(v)
    if not hops:
        return dist
    pit = mem.pit
    for i in range(mem.N):
        e = env[i] or nf[i]
        if e == E_WALL or e == E_VOID:
            continue
        ix, iy = i % W, i // W
        best = dist.get(i, INF)
        for s, t0 in src:
            if not pit_ok(mem, s, i):
                continue
            sx, sy = s % W, s // W
            c = t0 + hop_lb(((ix - sx) ** 2 + (iy - sy) ** 2) ** 0.5)
            if c < best:
                best = c
        if best < INF:
            dist[i] = best
    return dist
