"""guard.zone (v110, docs/build-v110-zone-guard-2026-12-01.md): a home builder keeps the distance edge over an enemy
builder near my harvesters and my core-side line, and answers it at once.

Why (source: user, docs/RULINGS.md 2026-12-01 16:1x, replay reviews 7d1d4735 / 6ffd100a): harvesters are the most valuable
asset; once one breaks the game snowballs. Our builders did not react to enemy builders working on our side (fano A: a TF
builder stood in the middle of our side and built a sentinel at (3,7); samso A: "can't keep up with the tempo"; hallands
B: a Clankers builder parked at (23,26) and spiked our main line). The user's rule: for every tile an enemy builder could
spike next to a harvester (its 8 neighbours) or next to the line near my core, my defender's Manhattan distance must not
exceed the approaching enemy builder's (builders move only in the 4 cardinal directions, fcode _types.Direction.is_cardinal,
so Manhattan is the walking distance). Engine facts used: a spike hits every enemy on its 8 neighbours for 12 every 4
rounds (SPIKE_DAMAGE / SPIKE_FIRE_COOLDOWN), a mine is hidden and does 40 = a builder's HP (MINE_DAMAGE), builds go only on
an orthogonal neighbour of the builder, a builder's attack hits only a building (2 a hit), and every standing building
raises the cost scale (so the guard spends little and only while an intruder is seen).

What: critical tiles = the free (no building, not wall / pit) tiles Chebyshev 1 of my harvesters, and of my conveyors /
splitters within Chebyshev `z` of my core block. An intruder = an enemy builder I see within r2 of my core and on my side
(Manhattan to my core + SIDE <= Manhattan to the enemy core, mapmem.enemy_guess). Threatened tiles = critical tiles within
Manhattan `h` of an intruder; dE(t) = the nearest intruder's Manhattan distance to t. Score of a position p = max over
threatened t of (|p - t|_1 - (dE(t) - 1)): my spike / mine takes a round to build, so the user's <= rule is kept one round
stricter (docs/grid-games-research-2026-12-01.md 2); <= 0 = the edge holds. Using the spike tile t with dE(t) counts the
enemy's 20 standing tiles of a harvester (orthogonal neighbours of its 8 neighbours) implicitly: it builds on t from an
orthogonal neighbour, one step short of t. Guards (several intruders get one each, the 0Zeta guard's failure, research 7):
the intruders by their nearness to a threatened tile each take the lowest-scoring free builder of mine I see, scored on
the tiles that intruder is nearest to, up to n guards.
Near = an intruder within Manhattan 2 of a threatened tile; urgent = near, or standing still since my last turn within 4.
  act (Builder.turn, right after land.intercept; a guard that is not spare (_spare) acts only while urgent):
  1. spike: an urgent intruder with no spike of mine within Chebyshev 1: a spike on a free tile Chebyshev 1 of it and
     orthogonally beside me (not ore, not within Chebyshev CORE_BAND of my core block: a spike blocks my own walks and
     line entrances);
  2. mine: an orthogonal neighbour of an urgent intruder that is nearer to its nearest threatened tile than it is (its next
     step), free and orthogonally beside me (at most 2 per intruder tile per guard);
  place (Builder.turn, after the home alerts and the raid, before the pulse / task branches):
  3. one step to the best-scoring standable orthogonal neighbour, or hold when none scores better than my tile. Only a
     spare builder (no task, its last turn idle or guarding) walks or holds when busy_walk is 0; with busy_walk 1 a busy one
     walks while an intruder is near and my score is above 0, and never holds (the user's "spare builders").
Spends keep `keep` after the price, plus the threat R* while a turret threat (class 2) is seen (world_econ.b_threat_r, as
mines.react), and obey world_econ.hold (kind "zguard"); at most `cap` spikes + mines per builder, one per 2 rounds. While a
turret threat is seen, place does nothing (the rush answer and the economy keep the builders: fano A v RUSHT seed 1 went
W -> L with it). Nothing changes while no intruder is seen. Marks: DL guard.zone spike / mine / go / hold
(go and hold once per intruder tile change, with the score); v117 safe: DL guard.zone line (a line tile refused, once per
builder and tile).
Setting: guard.zone = (r2, h, keep, cap, n[, z[, m[, busy_walk[, safe]]]]) or False (z default 3; m default 1: a critical tile must touch at least
m of those buildings of mine; m 2 keeps only the spike stands one healer cannot outlast, docs/nypc-2nd-analysis-2026-12-01.md;
the eighth element 0 = a builder with a task of its own never walks for the guard, only acts; the ninth element safe 1 =
the v117 line-safe guard, docs/build-v117-zone-guard-rollout-2026-12-01.md: no spike / mine on a line tile (_line_keep) or
a harvester's last outlet (_outlet_cut), a spike only beside an intruder that stood still beside a damaged building
of mine, and a spare builder walks / holds only while its intruder is near; 0 / absent = v110, game for game)."""
from fcode import EntityType, Position

import foetrack
import world_econ
import comms
from mapmem import K_CONV, K_SPLIT, K_HARV, K_TUR, K_MINE
from run_dlog import dl

N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
N8 = tuple((dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy)
CPU_US = 4000    # skip the guard when this turn has already used this much CPU (us; the turn limit is 10 ms)
NT = 40          # at most this many threatened tiles (the nearest to an intruder)
SIDE = 2         # an intruder is nearer my core than the enemy core by at least this (Manhattan)
CORE_BAND = 2    # no guard spike within this Chebyshev distance of my core block: a spike blocks both teams' walks and my
                 # lines' entrance tiles (samso A v CUTT seed 1: guard spikes at (5,6) (4,8) (3,7) beside core (3,5), harvesters
                 # lost 1 -> 5, W -> L; docs/grid-games-research-2026-12-01.md 6)


def _cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def _man(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def _band(c, p):
    """Chebyshev distance from p to my 2x2 core block (top-left c)."""
    dx = 0 if c[0] <= p[0] <= c[0] + 1 else min(abs(p[0] - c[0]), abs(p[0] - c[0] - 1))
    dy = 0 if c[1] <= p[1] <= c[1] + 1 else min(abs(p[1] - c[1]), abs(p[1] - c[1] - 1))
    return max(dx, dy)


def _critical(b, c, z, m=1):
    """Free tiles Chebyshev 1 of my harvesters, and of my conveyors / splitters within Chebyshev z of my core block, that
    touch (Chebyshev 1) at least m of those buildings of mine. m 2: a spike there hits two of my tiles at once, which one
    healer (+4 a round) cannot outlast (a spike does 12 per 4 rounds = 3 a round per tile; NYPC 2nd-place lesson,
    docs/nypc-2nd-analysis-2026-12-01.md); a one-tile spike stand is left to the heal / relink answers."""
    mem = b.mem
    W, H = b.W, b.H
    bk, bt, env = mem.bkind, mem.bteam, mem.env
    out = {}
    for v in range(W * H):
        k = bk[v]
        if bt[v] != 1 or k not in (K_HARV, K_CONV, K_SPLIT):
            continue
        x, y = v % W, v // W
        if k != K_HARV:
            # Chebyshev distance to the 2x2 core block
            dx = 0 if c[0] <= x <= c[0] + 1 else min(abs(x - c[0]), abs(x - c[0] - 1))
            dy = 0 if c[1] <= y <= c[1] + 1 else min(abs(y - c[1]), abs(y - c[1] - 1))
            if max(dx, dy) > z:
                continue
        for dx, dy in N8:
            nx, ny = x + dx, y + dy
            if 0 <= nx < W and 0 <= ny < H:
                u = ny * W + nx
                if bk[u] == 0 and env[u] not in (2, 5):
                    out[(nx, ny)] = out.get((nx, ny), 0) + 1
    return set(t for t, k in out.items() if k >= m)


def _ctx(b, ct, r):
    """This turn's view (computed once a turn): None, or (foes, mine_b, here, dE, urgent, near, crit)."""
    if b.zg_ctx_r == r:
        return b.zg_ctx
    b.zg_ctx_r = r
    b.zg_ctx = None
    try:
        if ct.get_cpu_time_elapsed() > CPU_US:
            return None             # the turn is already long (10 ms limit): skip the guard this turn
    except Exception:
        pass
    cfg = b.zg_cfg
    c = b.core_xy()
    if c is None:
        return None
    r2, h = cfg[0], cfg[1]
    z = cfg[5] if len(cfg) > 5 else 3
    ec = b.mem.enemy_guess(c)
    me = ct.get_team()
    foes = []
    mine_b = []
    try:
        for u in ct.get_nearby_units():
            if ct.get_entity_type(u) != EntityType.BUILDER_BOT:
                continue
            q = ct.get_position(u)
            if ct.get_team(u) == me:
                mine_b.append((q.x, q.y))
            elif (q.x - c[0]) ** 2 + (q.y - c[1]) ** 2 <= r2 and \
                    (ec is None or _man((q.x, q.y), c) + SIDE <= _man((q.x, q.y), ec)):
                foes.append((q.x, q.y))     # an intruder: near my core and on my side of the map
    except Exception:
        return None
    ent = {}                        # track.share (P1): intruder tile -> its board entry
    lin = set()                     # board-only intruders (not in my sight) that stood still: urgent like a seen one
    if b.trk_cfg:
        seen = set(foes)
        foetrack.note(b, r, sorted(seen))
        for e in foetrack.foes(b, r):
            q = e["p"]
            if q in seen:
                ent[q] = e
            elif (q[0] - c[0]) ** 2 + (q[1] - c[1]) ** 2 <= r2 and                     (ec is None or _man(q, c) + SIDE <= _man(q, ec)) and not ct.is_in_vision(Position(q[0], q[1])):
                foes.append(q)      # the core's (or my earlier) sighting of an intruder I do not see now
                ent[q] = e
                if foetrack.held(b, e):
                    lin.add(q)
    prev = b.zg_prev if b.zg_prev_r == r - 1 else set()
    b.zg_prev = set(foes)
    b.zg_prev_r = r
    b.zg_still = (set(foes) & prev) | lin     # v117: intruders on the same tile as my last turn (or lingering on the board)
    if not foes:
        return None
    if b.zg_crit is None or r - b.zg_crit_r >= 5 or b.mem.lost3:
        b.zg_crit = _critical(b, c, z, cfg[6] if len(cfg) > 6 else 1)
        b.zg_crit_r = r
    crit = b.zg_crit
    if not crit:
        return None
    head = {}                       # track.share: intruder -> the critical tiles it heads to (foetrack.cands; None = any)
    for f, e in ent.items():
        try:
            head[f] = foetrack.cands(b, e, crit, r)
        except Exception:
            head[f] = None
    dE = {}
    own = {}                        # threatened tile -> its nearest intruder (ties: the lower tile)
    dist = _man
    if getattr(b, "zg_hop", False):     # guard.hop (v131): count one launcher hop (mgraph.hop1, a lower bound)
        import mgraph
        dist = mgraph.hop1
    for t in crit:
        ds = [(dist(f, t), f[1], f[0]) for f in foes if head.get(f) is None or t in head[f]]
        if not ds:
            continue
        d, fy, fx = min(ds)
        f = (fx, fy)
        if d <= h:
            dE[t] = d
            own[t] = f
    if not dE:
        return None
    if len(dE) > NT:                # the NT threatened tiles nearest an intruder (they decide the max in the score)
        keep_t = sorted(dE, key=lambda t: (dE[t], t[1], t[0]))[:NT]
        dE = {t: dE[t] for t in keep_t}
        own = {t: own[t] for t in keep_t}
    pos = ct.get_position()
    here = (pos.x, pos.y)
    if here not in mine_b:
        mine_b.append(here)
    near = {f for f in foes if min(_man(f, t) for t in dE) <= 2}
    urgent = near | {f for f in foes if (f in prev or f in lin) and min(_man(f, t) for t in dE) <= 4}
    b.zg_ctx = (foes, mine_b, here, dE, urgent, near, c, own)
    return b.zg_ctx


def _spare(b):
    """A spare builder: no task of its own, and its last turn went to nothing (idle_n) or to this guard. A builder that
    merely has no task this turn is about to pick one (dec_claim.pick_task runs after this branch): guarding it would
    take it off the economy (samso A v RUSHT / mirror seed 1: 'go' 18-34, harvesters lost 0-2 -> 4-6, W -> L)."""
    return b.task is None and (b.idle_n >= 1 or b.state == "zguard")


def _score(dE, p):
    """max over the threatened tiles of (my walk - (the intruder's walk - 1)): a spike / mine of mine takes a round to
    build, so I must be one round ahead of the user's <= rule to answer it (docs/grid-games-research-2026-12-01.md 2).
    <= 0: the edge holds."""
    return max(_man(p, t) - d + 1 for t, d in dE.items())


def _guard(b, ctx):
    """My intruder's threatened tiles {tile: dE} when I am a guard, else None. Several intruders get a guard each
    (Halite IV's 0Zeta-type guard breaks when several attack at once, docs/grid-games-research-2026-12-01.md 7): the
    intruders in order of their nearness to a threatened tile, each takes the lowest-scoring free builder of mine I see
    for its own tiles (the tiles it is the nearest intruder to), up to n guards."""
    if b.zg_asg_r == b.zg_ctx_r:
        return b.zg_asg
    b.zg_asg_r = b.zg_ctx_r
    b.zg_asg = None
    foes, mine_b, here, dE, own = ctx[0], ctx[1], ctx[2], ctx[3], ctx[7]
    W = b.W
    order = sorted(set(own.values()), key=lambda f: (min(d for t, d in dE.items() if own[t] == f), f[1], f[0]))
    free = list(mine_b)
    for f in order[:b.zg_cfg[4]]:
        sub = {t: d for t, d in dE.items() if own[t] == f}
        p = min(free, key=lambda q: (_score(sub, q), q[1] * W + q[0]))
        if p == here:
            b.zg_asg = (f, sub)
            return b.zg_asg
        free.remove(p)
        if not free:
            break
    return None


def _safe(b):
    """guard.zone ninth element (v117): 1 = the line-safe guard (docs/build-v117-zone-guard-rollout-2026-12-01.md)."""
    cfg = b.zg_cfg
    return len(cfg) > 8 and bool(cfg[8])


def _line_keep(b, c):
    """v117: tiles a guard spike / mine must not take (a spike or a mine is a building: no builder walks on it and no line
    can be laid on it, fcode is_tile_passable). The tile indices of
      1. my task's planned jobs (dec_claim.plan: the chain's conveyors and the harvester of my ore, receiver end first);
      2. my lost conveyors (mapmem.lost_cd: relink / regrow / unspike.trunk lay them again on the same tile);
      3. my lines' tips: the free tile a conveyor / splitter of mine faces (the line goes on there);
      4. my core's 8 entrance tiles (comms.entrance_tiles: every line ends on one).
    Recomputed only when a spend is tried (act), not every turn."""
    mem = b.mem
    W, H = b.W, b.H
    out = set()
    t = b.task
    if t is not None and t.get("jobs"):
        for j in t["jobs"]:
            if len(j) > 1 and isinstance(j[1], int):
                out.add(j[1])
    out.update(mem.lost_cd.keys())
    bk, bt, bd = mem.bkind, mem.bteam, mem.bdir
    for v in mem.conv:
        if bt[v] == 1 and bk[v] in (K_CONV, K_SPLIT) and bd[v] > 0:
            u = mem.step(v, bd[v] - 1)
            if u >= 0 and bk[u] == 0:
                out.add(u)
    for (x, y) in comms.entrance_tiles(c[0], c[1]):
        if 0 <= x < W and 0 <= y < H:
            out.add(y * W + x)
    return out


def _outlet_cut(b, x, y):
    """v117: True when a building on (x, y) would leave a harvester of mine orthogonally beside it with no orthogonal
    neighbour that is free (not wall / pit / ore, no building) or a conveyor / splitter of mine: the harvester could then
    deliver nowhere (its last outlet)."""
    mem = b.mem
    W, H = b.W, b.H
    bk, bt, env = mem.bkind, mem.bteam, mem.env
    for dx, dy in N4:
        hx, hy = x + dx, y + dy
        if not (0 <= hx < W and 0 <= hy < H):
            continue
        h = hy * W + hx
        if bk[h] != K_HARV or bt[h] != 1:
            continue
        ok = False
        for ex, ey in N4:
            qx, qy = hx + ex, hy + ey
            if (qx, qy) == (x, y) or not (0 <= qx < W and 0 <= qy < H):
                continue
            q = qy * W + qx
            if (bk[q] == 0 and env[q] not in (2, 3, 4, 5)) or (bt[q] == 1 and bk[q] in (K_CONV, K_SPLIT)):
                ok = True
                break
        if not ok:
            return True
    return False


def act(b, ct, r):
    """Phase 1 (after land.intercept): a spike beside an urgent intruder, else a mine on an intruder's next step. True
    when built."""
    ctx = _ctx(b, ct, r)
    if ctx is None:
        return False
    g = _guard(b, ctx)
    if g is None:
        return False
    foes, mine_b, here, _dE, urgent, near, c = ctx[:7]
    f0, dE = g                      # my intruder and its threatened tiles
    urgent = urgent & {f0}
    near = near & {f0}
    cfg = b.zg_cfg
    keep, cap = cfg[2], cfg[3]
    if not _spare(b) and not urgent:
        return False
    if not ct.can_act() or b.zg_k >= cap or r - b.zg_r < 2:
        return False
    mem = b.mem
    W, H = b.W, b.H
    me = ct.get_team()
    fp = set((c[0] + dx, c[1] + dy) for dx in (0, 1) for dy in (0, 1))
    safe = _safe(b)
    keep_t = _line_keep(b, c) if safe else ()

    def free(x, y):
        if not (0 <= x < W and 0 <= y < H):
            return False
        v = y * W + x
        if not (mem.env[v] not in (2, 3, 4, 5) and mem.bkind[v] == 0 and (x, y) not in fp and
                (x, y) not in foes and (x, y) not in mine_b):
            return False
        if safe and (v in keep_t or _outlet_cut(b, x, y)):
            b.stats["zg_lineskip"] = b.stats.get("zg_lineskip", 0) + 1     # v117: a line tile refused
            lm = b.__dict__.setdefault("zg_lmark", set())
            if v not in lm:
                lm.add(v)
                dl(b.cfg, ct, "guard.zone", "line", "at=%d,%d why=%s" % (x, y, "keep" if v in keep_t else "outlet"),
                   (x, y), b)
            return False
        return True

    try:
        stock = ct.get_global_resources()
        need = keep
        if world_econ.b_threat_cls(b, ct, r) >= 2:
            need = max(need, keep + world_econ.b_threat_r(b, ct, r))    # R*: the counter-sentinel money (as mines.react)
        sp = []
        hurt = set()                # v117 safe: my damaged buildings in sight (an intruder beside one is attacking it)
        for bid in ct.get_nearby_buildings():
            if ct.get_team(bid) == me and ct.get_entity_type(bid) == EntityType.SPIKE:
                q = ct.get_position(bid)
                sp.append((q.x, q.y))
            elif safe and ct.get_team(bid) == me and ct.get_hp(bid) < ct.get_max_hp(bid):
                q = ct.get_position(bid)
                hurt.add((q.x, q.y))
    except Exception:
        return False
    # 1. a spike beside an urgent intruder with no spike of mine beside it. v117 safe: only an intruder that stood still
    #    since my last turn orthogonally beside a damaged building of mine - it is attacking it (a builder's attack is 2 a
    #    hit on an orthogonal neighbour, fcode can_fire) and stays. A spike hits 12 every 4 rounds (SPIKE_DAMAGE /
    #    SPIKE_FIRE_COOLDOWN): 13 rounds beside a 40-HP builder to kill it; a walking one passes its 3x3 in 1-3 rounds
    #    and takes at most one hit, so the spike's 20 Ti buy nothing then (samso A v RUSHT / mirror seed 1: spikes beside
    #    walking intruders, 0 killed, the stock our raider's spikes and the finishing sentinel needed went, W -> L). The
    #    walking intruder gets the mine on its next step instead (6 Ti, 40 = a builder's HP).
    cost = ct.get_spike_cost()
    if safe:
        sp_on = {f for f in urgent & b.zg_still if any(_man(f, q) == 1 for q in hurt)}
    else:
        sp_on = urgent
    if sp_on and stock - cost >= need and not world_econ.hold(b, ct, "zguard", cost):
        opts = []
        for f in sp_on:
            if any(_cheb(f, s) <= 1 for s in sp):
                continue
            for dx, dy in N4:
                x, y = here[0] + dx, here[1] + dy
                if _cheb((x, y), f) <= 1 and free(x, y) and _band(c, (x, y)) > CORE_BAND:
                    k = sum(1 for g in foes if _cheb(g, (x, y)) <= 1)
                    kc = sum(1 for t in dE if _cheb(t, (x, y)) <= 1)
                    opts.append((-k, -kc, y * W + x, x, y, f))
        opts.sort()
        for (_k, _kc, _v, x, y, f) in opts:
            P = Position(x, y)
            try:
                ok = ct.can_build_spike(P)
            except Exception:
                ok = False
            if ok:
                ct.build_spike(P)
                mem.set_building(y * W + x, -1, K_TUR, 1, 0)
                b.did = True
                b.zg_k += 1
                b.zg_r = r
                b.stats["zg_spike"] = b.stats.get("zg_spike", 0) + 1
                dl(b.cfg, ct, "guard.zone", "spike", "at=%d,%d foe=%d,%d ti=%d" % (x, y, f[0], f[1], stock), (x, y), b)
                return True
    # 2. a mine on an urgent intruder's next step toward its nearest threatened tile
    cost = ct.get_mine_cost()
    if urgent and stock - cost >= need and not world_econ.hold(b, ct, "zguard", cost):
        opts = []
        for f in urgent:
            if b.zg_mines.get(f, 0) >= 2:
                continue
            tt = min(dE, key=lambda t: (_man(f, t), t[1] * W + t[0]))
            d0 = _man(f, tt)
            for dx, dy in N4:
                x, y = f[0] + dx, f[1] + dy
                if _man((x, y), here) == 1 and _man((x, y), tt) < d0 and free(x, y):
                    opts.append((_man((x, y), tt), y * W + x, x, y, f))
        opts.sort()
        for (_d, _v, x, y, f) in opts:
            P = Position(x, y)
            try:
                ok = ct.can_build_mine(P)
            except Exception:
                ok = False
            if ok:
                ct.build_mine(P)
                mem.set_building(y * W + x, -1, K_MINE, 1, 0)
                b.did = True
                b.zg_k += 1
                b.zg_r = r
                b.zg_mines[f] = b.zg_mines.get(f, 0) + 1
                b.stats["zg_mine"] = b.stats.get("zg_mine", 0) + 1
                dl(b.cfg, ct, "guard.zone", "mine", "at=%d,%d foe=%d,%d ti=%d" % (x, y, f[0], f[1], stock), (x, y), b)
                return True
    return False


def place(b, ct, r):
    """Phase 2 (before the pulse / task branches): walk to the best-scoring tile within Manhattan RAD, or hold. A builder
    with a task of its own walks only while an intruder is within Manhattan 2 of a critical tile, and never holds."""
    ctx = _ctx(b, ct, r)
    if ctx is None:
        return False
    g = _guard(b, ctx)
    if g is None:
        return False
    foes, mine_b, here, _dE, urgent, near, c = ctx[:7]
    f0, dE = g                      # my intruder and its threatened tiles
    urgent = urgent & {f0}
    near = near & {f0}
    busy = not _spare(b)
    if busy and (not near or (len(b.zg_cfg) > 7 and not b.zg_cfg[7])):
        return False
    if not near and _safe(b):
        # v117 safe: a spare builder walks / holds for the guard only while its intruder is within Manhattan 2 of a
        # threatened tile (its build can come in the next round or two, and my answer - the mine on its next step - needs
        # me within Manhattan 2 of it). Farther off the builder goes back to the economy (tjorn A v CUTT seed 1 without
        # this rule: go 12 / hold 8 marks, no build, W r1000 -> L r497; with it W r523).
        return False
    try:
        if world_econ.b_threat_cls(b, ct, r) >= 2:
            return False        # a turret threat: the rush answer (defend) and the economy keep the builders
    except Exception:
        return False
    mem = b.mem
    W, H = b.W, b.H
    s0 = _score(dE, here)
    if busy and s0 <= 0:
        return False
    best = None
    for dx, dy in N4:               # one greedy step a turn (a wider search cost 60 x |tiles| scores: TLE on hallands B)
        x, y = here[0] + dx, here[1] + dy
        if not (0 <= x < W and 0 <= y < H):
            continue
        v = y * W + x
        if not b.stand_ok(v) or (x, y) in foes or (x, y) in mine_b:
            continue
        k = (_score(dE, (x, y)), mem.env[v] in (3, 4), v)
        if best is None or k < best[0]:
            best = (k, v, x, y)
    key = tuple(sorted(foes))
    if best is None or best[0][0] >= s0:
        if busy:
            return False
        if b.zg_mark != ("hold", key):
            b.zg_mark = ("hold", key)
            dl(b.cfg, ct, "guard.zone", "hold", "s=%d foes=%d" % (s0, len(foes)), here, b)
        b.stats["zg_hold"] = b.stats.get("zg_hold", 0) + 1
        return True
    res = b.go(ct, {best[1]}, ("zguard", best[1]))
    if res in ("moved", "wait"):
        if b.zg_mark != ("go", key):
            b.zg_mark = ("go", key)
            dl(b.cfg, ct, "guard.zone", "go", "to=%d,%d s=%d->%d" % (best[2], best[3], s0, best[0][0]), (best[2], best[3]), b)
        b.stats["zg_go"] = b.stats.get("zg_go", 0) + 1
        return True
    return False
