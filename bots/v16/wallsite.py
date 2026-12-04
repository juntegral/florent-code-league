"""H12 wall the spike sites (user 2026-12-04 17:5x, approved 18:0x, docs/RULINGS.md): when an enemy builder can reach
our line soon, a builder of ours by it puts barriers on the empty tiles beside our line that the enemy could build a spike
on, nearest to the enemy first, and on the one-tile gap the enemy would walk through to get there.

Observed (server match 3dab1b16 game 6 hallands, Merch = A): barriers (10,3) r51 and (8,3) r97 on both sides of Merch's
conveyor column (9,3); (4,3),(4,1) r121-124 while our raider stood at (5,1); a barrier row (0..3,4) r154-162 closing the
west approach; (5,1),(5,3) r191-192 right after our raider left.

Engine facts (docs/florent-docs.md, fcode/_types.py): a builder acts on an orthogonally adjacent tile only (958, 1366),
moves one tile a round (move cooldown 1) and cannot walk through a barrier; a barrier costs 3 Ti base (BARRIER_BASE_COST)
and +1% scale (1334), 30 HP (BARRIER_MAX_HP), a builder hit does 2 (15 hits to clear); a spike hits all 8 neighbours for
12 every SPIKE_STRIKE (4) rounds (1119), so a conveyor (20 HP) dies on the second strike and a harvester (30) on the third.

Rule (s_wallsite, a builder step after s_defend; t_wall in the sentry's chain):
  - raiders: enemy builders on our half (nearer our core than the enemy core guess);
  - a site is an empty tile (not ore, not our line / lost line / core ring) within Chebyshev 1 of a live line piece of
    ours; the enemy reaches it when it can walk to a tile orthogonally beside it within one spike strike cycle
    (SPIKE_STRIKE steps: what it can do before the first strike of a spike it builds now could be answered);
  - our builder takes a site it can stand beside within the same horizon, the enemy's nearest first;
  - value test (ledger): the Ti a round of the harvesters a spike there would cut (the harvesters it kills and those
    upstream of the belts it kills, ledger.line_values) over the threat's life (ledger.RESPONSE + SPIKE_LIFE, the time
    our side-spike answer needs) plus their rebuild price, against the barrier's price and its +1% scale tax on our
    spending to the end of the game (the barrier is not taken down again);
  - one-tile gap: a walkable tile on the enemy's shortest walk to that site, whose block makes the enemy's walk to every
    site of the horizon longer than the horizon, built when it is nearer to us than the site;
  - hard: no barrier on our core's ring, on a tile a standing conveyor of ours points into (builder.feeds_into: the open
    end of a chain being laid), on a tile whose block closes an open inlet (nav.open_inlets before / after), on
    ore or beside unbuilt ore, on our own line, lost line or own planned chain tiles, or where our own walks are cut
    (a site: builder.cuts; a gap: our core must still walk to every live line piece and to the enemy core guess).
  - not while the Ti is held for a spike answer (defense.reserve, spike=False keeps a spike's price when one waits)."""
from collections import deque

import ledger
import nav
from const import (E_EMPTY, E_TI, E_VOID, E_VOLT, E_WALL, J_DEF, K_BAR, K_CONV, K_HARV, K_MINE, K_NONE, K_SPLIT, SPIKE_STRIKE,
                   T_OWN)

REACH = SPIKE_STRIKE      # steps: an enemy that can stand beside a site within one spike strike cycle can spike it soon
LINE = (K_HARV, K_CONV, K_SPLIT)


def _bfs(m, start, block=(), limit=3000):
    """Walked steps from start (tiles a builder can stand on), with `block` closed."""
    W, H = m.W, m.H
    env, bk, bt = m.env, m.bk, m.bt
    dist = {start: 0}
    dq = deque([start])
    n = 0
    while dq and n < limit:
        u = dq.popleft()
        n += 1
        ux, uy = u % W, u // W
        for _d, dx, dy in m.cd4:
            vx, vy = ux + dx, uy + dy
            if vx < 0 or vy < 0 or vx >= W or vy >= H:
                continue
            v = vy * W + vx
            if v in dist or v in block:
                continue
            e = env[v]
            if e == E_WALL or e == E_VOID:
                continue
            k = bk[v]
            if not (k == K_NONE or k == K_CONV or k == K_SPLIT or (k == K_MINE and bt[v] == T_OWN)):
                continue
            dist[v] = dist[u] + 1
            dq.append(v)
    return dist


class WallSiteMixin:
    def _wl_piece(self, m, j):
        return m.bt[j] == T_OWN and m.bk[j] in LINE and (m.bk[j] == K_HARV or j in m.net) and j not in m.broken

    def _wl_value(self, ct, m, r, s, lv, memo=None):
        """Ti a spike on s would cost us: (the harvesters it cuts x their line value x the threat's life) plus the
        rebuild price of the pieces it kills. memo: belt tile -> its upstream harvesters, shared over many sites
        (standmine.py's threat map values every site beside our line at once)."""
        cut = set()
        rebuild = 0
        for j in m.nb8(s):
            if not self._wl_piece(m, j):
                continue
            if m.bk[j] == K_HARV:
                cut.add(j)
                rebuild += ct.get_harvester_cost()
            else:
                up = memo.get(j) if memo is not None else None
                if up is None:
                    up = ledger._upstream(m, j, T_OWN, lambda h: h not in m.broken)
                    if memo is not None:
                        memo[j] = up
                cut |= up
                rebuild += ct.get_conveyor_cost()
        life = min(max(0, 1000 - r), ledger.RESPONSE + ledger.SPIKE_LIFE)
        return sum(lv.get(h, 0.0) for h in cut) * life + rebuild, len(cut)

    def _wl_price(self, ct, m, r):
        """Barrier price plus its +1% scale tax on what we spend (about our income) to the end of the game."""
        scale = ct.get_scale_percent() / 100.0
        left = max(0, 1000 - r)
        return ct.get_barrier_cost() + ledger.our_income(m) * left * 0.01 / (scale + 0.01)

    def _wl_hard_ok(self, m, s, plan):
        """Hard constraints shared by sites and gaps (not the walk checks)."""
        if not m.buildable(s) or m.bk[s] != K_NONE or m.env[s] in (E_TI, E_VOLT) or m.env[s] != E_EMPTY:
            return False
        if s in m.net or s in m.broken or s in m.harv or s in plan or s in m.ebot or s in m.obot:
            return False
        if self.feeds_into(s):
            return False              # the open end of a chain being laid (builder.feeds_into; gaps do not call cuts)
        if m.core is not None and m.core_cheb(s, m.core) <= 1:
            return False
        for v, d in m.nb4(s):
            if m.env[v] in (E_TI, E_VOLT) and m.bk[v] == K_NONE:
                return False          # beside unbuilt ore: a chain to it may start here
        return True

    def _wl_inlets_ok(self, m, s, before):
        """No open inlet closed: neither nav.open_inlets (a chain to unbuilt ore or unseen ground) nor the health check's
        escape (experiments/2026-12-04-health/inlets.py: the free tiles from a free inlet reach free ore or a tile more
        than 6 from the core). A first run (local mt137_hallands_A) put a barrier at (4,1) by core (1,1) that nav took
        for closed already and the health check counted inlet (3,1) sealed."""
        if before - nav.open_inlets(m, {s}):
            return False
        return not (self._wl_escape(m, ()) - self._wl_escape(m, {s}))

    def _wl_escape(self, m, block):
        coreset = set(m.core_tiles(m.core))
        out = set()
        for c in coreset:
            for v0, d in m.nb4(c):
                if v0 in coreset or v0 in block or m.bk[v0] != K_NONE or m.env[v0] in (E_WALL, E_VOID, E_TI, E_VOLT):
                    continue
                seen = {v0}
                q = [v0]
                ok = False
                while q and not ok and len(seen) < 400:
                    u = q.pop()
                    for v, dd in m.nb4(u):
                        if v in seen or v in block or v in coreset:
                            continue
                        e = m.env[v]
                        if e in (E_TI, E_VOLT):
                            if m.bk[v] == K_NONE:
                                ok = True
                            continue
                        if e in (E_WALL, E_VOID) or m.bk[v] != K_NONE:
                            continue
                        if m.core_cheb(v, m.core) > 6:
                            ok = True
                        seen.add(v)
                        q.append(v)
                if ok or len(seen) >= 400:
                    out.add(v0)
        return out

    def _wl_own_walk_ok(self, m, s):
        """With s closed our core still walks to every live line piece's side and to the enemy core guess."""
        if m.core is None:
            return False
        start = None
        for c in m.core_tiles(m.core):
            for v, d in m.nb4(c):
                if v != s and m.walkable(v) and m.core_cheb(v, m.core) == 1:
                    start = v
                    break
            if start is not None:
                break
        if start is None:
            return False
        base = _bfs(m, start)
        cut = _bfs(m, start, {s})
        for j in list(m.harv) + list(m.net):
            if j in m.broken:
                continue
            for v, d in m.nb4(j):
                if v in base and v != s and v not in cut:
                    return False
        ec = m.enemy_core_guess()
        if ec is not None:
            et = set(m.core_tiles(ec))
            ring = {v for c in et for v, d in m.nb4(c) if v not in et}
            if any(v in base for v in ring) and not any(v in cut for v in ring):
                return False
        return True

    def s_wallsite(self, ct, r):
        m = self.mem
        if not m.ebot or m.core is None or not ct.can_act():
            return False
        if self.sentry is None and self.siege_member():
            return False              # raiders / siege builders keep their own job (raid.py)
        price_b = ct.get_barrier_cost()
        if ct.get_global_resources() < price_b + self.reserve(ct, r):
            return False
        ec = m.enemy_core_guess()
        raiders = [e for e in m.ebot if ec is None or m.core_d2(e, m.core) < m.core_d2(e, ec)]
        if not raiders:
            return False
        pieces = [j for j in list(m.harv) + list(m.net) if self._wl_piece(m, j)]
        if not pieces:
            return False
        here = self.me(ct)
        j = self.job
        plan = {t for t, d in (j.get("path") or ())} if (j is not None and j.get("k") == "ore") else set()
        # sites: empty tiles within Chebyshev 1 of our live line pieces near an enemy builder
        near = set()
        for e in raiders:
            for p in pieces:
                if m.cheb(p, e) <= REACH + 2:
                    for s in m.nb8(p):
                        if s not in near and self._wl_hard_ok(m, s, plan):
                            near.add(s)
        if not near:
            return False
        mine = self.walk_field(here)
        dclaims = [m.idx(x, y) for (x, y, jj) in self.board.claims(r, 2, self.slot) if jj == J_DEF and m.inb(x, y)]
        cands = []
        efield = {}
        for e in raiders:
            ef = _bfs(m, e, (), 400)
            efield[e] = ef
            for s in near:
                de = min([ef[v] for v, d in m.nb4(s) if v in ef] or [99])
                if de > REACH:
                    continue
                stands = [v for v, d in m.nb4(s) if v in mine and v not in m.ebot]
                if not stands:
                    continue
                du = min(mine[v] for v in stands)
                if du > REACH:
                    continue
                if any(m.cheb(c, s) <= 1 for c in dclaims):
                    continue           # another builder of ours is on it
                cands.append((de, du, m.ck(s), s, e))
        if not cands:
            return False
        cands.sort()
        lv = ledger.line_values(m)
        price = self._wl_price(ct, m, r)
        before = nav.open_inlets(m)
        tried = 0
        for de, du, _, s, e in cands:
            if tried >= 3:
                break
            val, nh = self._wl_value(ct, m, r, s, lv)
            if val <= price:
                continue
            tried += 1
            if self.cuts(s) or not self._wl_inlets_ok(m, s, before):
                continue
            # a one-tile gap on the enemy's walk to s that we reach first: closing it keeps the enemy out of reach of
            # every site in the horizon
            gap = self._wl_gap(m, e, efield[e], s, near, mine, plan, before)
            tgt, tag = (gap, "DEF.wallgap") if gap is not None else (s, "DEF.wallsite")
            return self._wl_build(ct, r, tgt, tag, e, val, price, nh)
        return False

    def _wl_gap(self, m, e, ef, s, near, mine, plan, before):
        stands = [v for v, d in m.nb4(s) if v in ef]
        if not stands:
            return None
        v = min(stands, key=lambda q: ef[q])
        # walk back from the stand to e along the field
        path = []
        n = 0
        while ef.get(v, 0) > 0 and n < REACH + 2:
            path.append(v)
            v = min((u for u, d in m.nb4(v) if ef.get(u, 99) == ef[v] - 1), key=lambda u: m.ck(u), default=None)
            if v is None:
                return None
            n += 1
        for g in path:
            if g not in mine or not self._wl_hard_ok(m, g, plan):
                continue
            gs = [u for u, d in m.nb4(g) if u in mine]
            if not gs or min(mine[u] for u in gs) >= min(mine.get(u, 99) for u, d in m.nb4(s)):
                continue
            ef2 = _bfs(m, e, {g}, 400)
            if any(min([ef2[u] for u, d in m.nb4(q) if u in ef2] or [99]) <= REACH for q in near):
                continue
            if not self._wl_inlets_ok(m, g, before) or not self._wl_own_walk_ok(m, g):
                continue
            return g
        return None

    def _wl_build(self, ct, r, t, tag, e, val, price, nh):
        m = self.mem
        here = self.me(ct)
        stands = {v for v, d in m.nb4(t) if m.walkable(v) and v not in self.danger and v not in m.ebot}
        if here not in stands:
            if not self.go(ct, stands):
                return False
            here = self.me(ct)
        p = m.pos(t)
        if m.man(here, t) == 1 and ct.can_act() and ct.can_build_barrier(p):
            ct.build_barrier(p)
            m.bk[t] = K_BAR
            m.bt[t] = T_OWN
            self.mark(ct, tag, m.xy(t), "vs", m.xy(e), "harv=%d" % nh, "val=%d" % val, "price=%d" % price)
        return (t, J_DEF)
