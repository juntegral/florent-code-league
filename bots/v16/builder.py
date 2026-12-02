"""Builder turn: one fixed-order priority chain (alex form, docs/reference-alex-structure.md 1.1); the team stance changes
values inside the links, never their order (docs/build-v16-2026-12-02.md 4.2).

  1 safety       step out of a known enemy spike's reach when no fight needs us there
  2 spike fight  enemy spike by our pieces: our spike on the side tile that hits it (and its healer), we stand outside
                 its reach and heal ours until it is gone (user rulings 2026-12-02 00:2x #2, 02:4x #5)
  3 building fight  enemy sentinel / gunner / launcher by our pieces, enemy wall on our line / ore / core ring: hit it
  4 intercept    enemy builder by our pieces: spike next to it, between it and what it attacks (user: stop the first rusher)
  5 repair       a cut conveyor or lost harvester of ours: build it again (user 02:4x #3: always reconnect)
  6 siege        SIEGE stance, siege builders: spike enemy lines and harvesters, hit the enemy core
  7 economy      harvester on the best ore and its conveyor chain home
  8 holes        mine the empty tiles around our harvesters and core ring (user F1 #1: empty tiles there are bad)
  9 explore / idle
Commitments (self.job) carry over turns with stickiness: a job is kept until done, broken or banned."""
from fcode import EntityType

import log
import nav
from comms import Board
from const import (CARD, CD, D8, DEFEND, E_EMPTY, E_TI, E_UNK, E_VOLT, J_DEF, J_FIX, J_HEAL, J_PULSE, J_MINE, J_ORE, J_SIEGE,
                   K_BAR, K_CONV, K_CORE, K_GUN, K_HARV, K_LAU, K_MINE, K_NONE, K_SENT, K_SPIKE, OPEN, RACE, SIEGE,
                   T_ENEMY, T_OWN, TH_BOT, TH_HARV, TH_LINE, TH_SPIKE, TH_TURRET, TH_WALL)
from mem import Mem
from fcode import Direction

DIR8 = (Direction.NORTH, Direction.NORTHEAST, Direction.EAST, Direction.SOUTHEAST, Direction.SOUTH,
        Direction.SOUTHWEST, Direction.WEST, Direction.NORTHWEST)

GOLDEN = 2.399963
# deny mines (choke fence + core lines): off. Dev games: 11-20 mines by r40-120 took the titanium the economy needed
# (b101 A vs CUTT r120: 20 mines, 5 harvesters, 290 collected against 8 harvesters, 880) and v15 finds mines.
DENY_ON = False
# sentinel posts on our core lines: off. Dev set e25 -> e27 (posts on): 8 games lost that were won, 1 won (titanium
# and cost scale taken from the economy and the counter-sentinel reserve).
POST_ON = False
RAID_ON = False


class Builder:
    def __init__(self, ct):
        self.mem = Mem(ct)
        self.board = Board()
        try:
            self._crossable = ct.pit_crossable()
        except Exception:
            self._crossable = True
        self.idx = None
        self.slot = 0
        self.job = None
        self.djob = None
        self.ban = {}
        self.born = ct.get_current_round()
        self.expl = None
        self.stats = {}
        self.fixed = 0
        self.last_pos = None
        self.idle_n = 0
        self.stuck = 0

    # ================================================================ helpers
    def me(self, ct):
        p = ct.get_position()
        return p.y * self.mem.W + p.x

    def mark(self, ct, tag, *a):
        self.stats[tag] = self.stats.get(tag, 0) + 1
        log.dl(ct, tag, *a)

    def go(self, ct, goals, avoid_danger=True):
        """One step toward the nearest goal. True when a move was made."""
        if not goals:
            return False
        m = self.mem
        here = self.me(ct)
        res = nav.walk(m, here, goals, None, 3000, self.danger if avoid_danger else None)
        if res is None or res[0] < 0:
            return False
        d = CARD[res[0]]
        if ct.can_move(d):
            ct.move(d)
            return True
        # blocked by a unit: try the other cardinal steps that do not increase the distance much
        for k in range(4):
            if k != res[0] and ct.can_move(CARD[k]):
                dx, dy = CD[k]
                v = here + dy * m.W + dx
                if v not in self.danger:
                    if self.stuck >= 2:
                        ct.move(CARD[k])
                        return True
        return False

    def cuts(self, s, limit=80):
        """True when a blocking building on s would split the walkable tiles around it (our own spike walling our
        base in: game b226 r100, docs/build-v16-2026-12-02.md 5)."""
        m = self.mem
        nbs = [v for v, d in m.nb4(s) if m.walkable(v)]
        if len(nbs) <= 1:
            return False
        from collections import deque
        seen = {nbs[0]}
        dq = deque([nbs[0]])
        want = set(nbs[1:])
        n = 0
        while dq and want and n < limit:
            u = dq.popleft()
            n += 1
            for v, d in m.nb4(u):
                if v == s or v in seen or not m.walkable(v):
                    continue
                seen.add(v)
                want.discard(v)
                dq.append(v)
        return bool(want)

    def stand_tiles(self, t, danger_ok=False, away_from=None):
        """Tiles orthogonally next to t a builder can stand on."""
        m = self.mem
        out = set()
        for v, d in m.nb4(t):
            if not m.walkable(v):
                continue
            if not danger_ok and v in self.danger:
                continue
            if away_from is not None and m.cheb(v, away_from) <= 1:
                continue
            out.add(v)
        return out

    def adjacent(self, here, t):
        return self.mem.man(here, t) == 1

    def can_spend(self, ct, cost, keep=0):
        return ct.get_global_resources() >= cost + keep

    # ================================================================ turn
    def turn(self, ct):
        r = ct.get_current_round()
        m = self.mem
        b = self.board
        b.read(ct)
        if self.idx is None:
            n, rr = b.spawn()
            self.idx = n if ((r - 1 - rr) & 1023) <= 1 and n > 0 else (ct.get_id() % 8) + 1
            self.slot = (self.idx - 1) % 8
        m.sense(ct, r)
        self._ct = ct
        self.alarm = 0
        here = self.me(ct)
        self.stuck = self.stuck + 1 if here == self.last_pos else 0
        self.last_pos = here
        self.phase, self.since, self.home, self.heal_need, self.pulse_need, self.contact = b.stance()
        ec = b.ecore()
        if m.ecore is None and ec is not None:
            m.ecore = ec
        if m.ecore is not None and ec is None:
            b.put_ecore(ct, m.ecore)
        # danger: the reach of known enemy spikes
        dz = set()
        for i, (k, rr) in m.eturret.items():
            if k == K_SPIKE:
                dz.add(i)
                dz.update(m.nb8(i))
        self.danger = dz
        self.report(ct, r)
        claim = (here, 0)
        done = False
        for step in (self.s_safety, self.s_healcore, self.s_defend, self.s_repair, self.s_siege, self.s_raid,
                     self.s_deny,
                     self.s_econ, self.s_post, self.s_pulse, self.s_holes, self.s_explore):
            res = step(ct, r)
            if res:
                if isinstance(res, tuple):
                    claim = res
                done = True
                break
        if not done or claim[1] == 0:
            self.idle_n += 1
        else:
            self.idle_n = 0
        if not done:
            if self.s_retire(ct, r):
                return
            self.s_idle(ct, r)
        x, y = m.xy(claim[0])
        b.put_claim(ct, self.slot, r, x, y, claim[1])

    # ================================================================ reports
    def report(self, ct, r):
        """Enemy units by our pieces and our missing pieces go to the store for the team."""
        m = self.mem
        b = self.board
        assets = None
        n = 0
        for i in m.ebot:
            if assets is None:
                assets = self.asset_set()
            if self.near_assets(i, assets, 2):
                x, y = m.xy(i)
                b.put_threat(ct, r, TH_BOT, x, y)
                n += 1
                if n >= 2:
                    break
        for i, (k, rr) in m.eturret.items():
            if rr != r:
                continue
            if assets is None:
                assets = self.asset_set()
            if self.near_assets(i, assets, 2):
                x, y = m.xy(i)
                b.put_threat(ct, r, TH_SPIKE if k == K_SPIKE else TH_TURRET, x, y)
        for i, (kind, d, rr) in list(m.broken.items())[:2]:
            if rr == r:
                x, y = m.xy(i)
                b.put_threat(ct, r, TH_LINE if kind == "c" else TH_HARV, x, y, d)

    def asset_set(self):
        m = self.mem
        s = set(m.own_assets())
        if m.core is not None:
            s.update(m.core_tiles(m.core))
        return s

    def near_assets(self, i, assets, rad):
        m = self.mem
        if m.core is not None and m.core_cheb(i, m.core) <= rad + 2:
            return True
        for a in assets:
            if m.cheb(i, a) <= rad:
                return True
        return False

    def threats(self, r):
        """Known threats: own sight this turn plus fresh store reports. [(kind, tile)]"""
        m = self.mem
        out = []
        for (kind, x, y, a, d) in self.board.threats(r, 4):
            if not m.inb(x, y):
                continue
            t = m.idx(x, y)
            if t in m.vis:
                # a report our own eyes contradict: drop it for the team (stale reports pulled 5 builders onto a gone
                # spike in game b088, docs/build-v16-2026-12-02.md 5)
                if kind in (TH_SPIKE, TH_TURRET, TH_WALL) and m.bt[t] != T_ENEMY:
                    self.board.clear_threat(self._ct, x, y)
                    continue
                if kind == TH_BOT and t not in m.ebot:
                    continue
                if kind in (TH_LINE, TH_HARV) and m.bt[t] == T_OWN:
                    continue
            out.append((kind, t, d))
        return out

    # ================================================================ 1b heal the core under fire
    def s_healcore(self, ct, r):
        """The core is being hit: builders on the ring heal it (Clankers' repair role by the core, user review 02:4x #3;
        a heal is 4 HP for 1 Ti against a sentinel's 18 per 10 ammo). The core says how many healers it needs."""
        need = self.heal_need
        if not need:
            if self.djob is not None and self.djob.get("k") == "heal":
                self.djob = None
            return False
        m = self.mem
        if m.core is None:
            return False
        here = self.me(ct)
        foot = m.core_tiles(m.core)
        if m.core_cheb(here, m.core) > 20 or self.siege_member():
            return False
        am_healer = self.djob is not None and self.djob.get("k") == "heal"
        if self.guard():
            return False                      # the guard kills what shoots; healers only buy time
        need = min(need, max(1, self.board.alive_claims(r) - 1))
        if not am_healer:
            n = sum(1 for (x, y, j) in self.board.claims(r, 2, self.slot) if j == J_HEAL)
            if n >= need:
                return False
            self.djob = {"k": "heal", "t0": r}
            self.mark(ct, "HEAL.join", "need=%d" % need, "have=%d" % n)
        c0 = foot[0]
        for t in foot:
            if self.adjacent(here, t):
                p = m.pos(t)
                try:
                    if ct.can_heal(p):
                        ct.heal(p)
                        self.stats["heal"] = self.stats.get("heal", 0) + 1
                except Exception:
                    pass
                return (c0, J_HEAL)
        ring = set()
        for t in foot:
            ring |= {v for v in self.stand_tiles(t) if v not in foot}
        if self.go(ct, ring):
            return (c0, J_HEAL)
        return False

    # ================================================================ 1 safety
    def s_safety(self, ct, r):
        here = self.me(ct)
        if here not in self.danger:
            return False
        if self.djob is not None and self.djob.get("k") == "def" and self.djob.get("kind") == "spike":
            return False
        m = self.mem
        goals = set()
        for v, d in m.nb4(here):
            if m.walkable(v) and v not in self.danger:
                goals.add(v)
        if goals:
            for v in goals:
                for k, (dx, dy) in enumerate(CD):
                    if here + dy * m.W + dx == v and ct.can_move(CARD[k]):
                        ct.move(CARD[k])
                        self.mark(ct, "SAFE.out")
                        return (v, J_DEF)
        return False

    # ================================================================ 2 defence: one ranked list of threats
    def reserve(self, ct, r):
        """Titanium the economy leaves untouched while enemies are at home: the price of one counter-sentinel. Without
        it the sentinel squads of v15/RUSHT met us with 19-50 Ti in hand (dev games b062/b101, build doc 5)."""
        if r < 80 and self.alarm < 100:
            return 0
        # from r80 the price of one counter-sentinel always stays in the stock (dev b072 B vs v15: 17 harvesters to
        # 9 and ahead on titanium, lost at r246 to two healed sentinels with 122 Ti in hand against a 138 sentinel)
        return min(220, ct.get_sentinel_cost() + 10)

    def busy_chain(self):
        j = self.job
        return j is not None and j["k"] == "ore" and j.get("h")

    def near_core(self, i, rad):
        m = self.mem
        return m.core is not None and m.core_cheb(i, m.core) <= rad

    def hits_core(self, t, k):
        """An enemy sentinel / gunner on a line that reaches one of our core tiles (R-TUR-02)."""
        m = self.mem
        if m.core is None:
            return False
        tx, ty = m.xy(t)
        st, dg = (5, 4) if k == K_SENT else (3, 2)
        for c in m.core_tiles(m.core):
            cx, cy = m.xy(c)
            dx, dy = cx - tx, cy - ty
            if dx == 0 or dy == 0:
                if max(abs(dx), abs(dy)) <= st:
                    return True
            elif abs(dx) == abs(dy) and abs(dx) <= dg:
                return True
        return False

    def threat_list(self, r):
        """[(urgency, tile, kind)] kind in spike / turret / wall / bot."""
        m = self.mem
        assets = self.asset_set()
        out = {}

        def add(t, kind, u):
            if t not in out or out[t][0] < u:
                out[t] = (u, kind)
        for i, (k, rr) in m.eturret.items():
            if r - rr > 25:
                continue
            if k == K_SPIKE:
                if self.near_assets(i, assets, 1) or self.near_core(i, 3):
                    add(i, "spike", 50)
                elif self.near_assets(i, assets, 2):
                    add(i, "spike", 30)
            elif k == K_LAU:
                if self.near_assets(i, assets, 3):
                    add(i, "turret", 30)
            else:
                if self.hits_core(i, k):
                    add(i, "turret", 100)
                elif self.near_assets(i, assets, 3):
                    add(i, "turret", 60)
        for i, (k, rr) in m.ebuild.items():
            if r - rr > 30:
                continue
            if i in m.net or (i in m.ore and self.near_core(i, 8)) or self.near_core(i, 1):
                add(i, "wall", 25)
        for i in m.ebot:
            if self.near_core(i, 2):
                add(i, "bot", 55)
            elif self.near_assets(i, assets, 1):
                add(i, "bot", 35)
        for kind, t, d in self.threats(r):
            if t in out:
                continue
            if kind == TH_SPIKE:
                add(t, "spike", 45)
            elif kind == TH_TURRET:
                k = m.bk[t] if m.bt[t] == T_ENEMY else K_SENT
                add(t, "turret", 100 if self.hits_core(t, k) else 55)
            elif kind == TH_WALL:
                add(t, "wall", 25)
            elif kind == TH_BOT and self.near_core(t, 2):
                add(t, "bot", 50)
        return [(u, t, kind) for t, (u, kind) in out.items()]

    CAP = {"spike": 2, "turret": 3, "wall": 2, "bot": 1}

    def s_defend(self, ct, r):
        m = self.mem
        here = self.me(ct)
        tl = self.threat_list(r)
        self.alarm = max([u for u, t, kind in tl] or [0])
        if not tl:
            if self.djob is not None and self.djob["k"] == "def":
                self.djob = None
            return False
        dclaims = [m.idx(x, y) for (x, y, j) in self.board.claims(r, 2, self.slot) if j == J_DEF and m.inb(x, y)]
        cur = self.djob["t"] if (self.djob is not None and self.djob["k"] == "def") else None
        best, bsc, bk = None, None, None
        for u, t, kind in tl:
            dd = m.man(here, t)
            if dd > (30 if u >= 100 else 22 if u >= 50 else 12):
                continue
            if self.busy_chain() and u < 50 and dd > 6:
                continue
            if self.siege_member() and (u < 100 or dd > 8):
                continue
            # roles: the guard answers every threat; the others only threats on the core or within 5 tiles (dev game
            # b151 B vs v15: all builders in spike fights, 1-3 harvesters for 250 rounds against 12)
            if not self.guard() and u < 55 and dd > 5:
                continue
            cap = 5 if u >= 100 else self.CAP.get(kind, 2)
            if t != cur and sum(1 for c in dclaims if m.cheb(c, t) <= 2) >= cap:
                continue
            sc = u - dd + (15 if t == cur else 0)
            if bsc is None or sc > bsc:
                best, bsc, bk = t, sc, kind
        if best is None:
            return False
        if best != cur:
            self.djob = {"k": "def", "t": best, "kind": bk, "t0": r}
            self.mark(ct, "DEF.pick", bk, m.xy(best), "score=%d" % bsc)
        t = best
        if bk == "spike":
            return self.act_spike(ct, r, t)
        if bk == "turret":
            return self.act_turret(ct, r, t)
        if bk == "bot":
            return self.act_bot(ct, r, t)
        return self.act_hit(ct, r, t)

    def act_hit(self, ct, r, t):
        m = self.mem
        here = self.me(ct)
        p = m.pos(t)
        if self.adjacent(here, t):
            if t in m.vis and m.bt[t] != T_ENEMY:
                m.eturret.pop(t, None)
                m.ebuild.pop(t, None)
                return False
            if ct.can_fire(p):
                ct.fire(p)
                self.mark(ct, "DEF.hit", m.xy(t), "k=%d" % m.bk[t])
            return (t, J_DEF)
        if self.go(ct, self.stand_tiles(t)):
            return (t, J_DEF)
        return False

    def act_turret(self, ct, r, t):
        """Enemy sentinel / gunner / launcher: our sentinel on its line when we hold ammo, our spike beside it, hits."""
        m = self.mem
        here = self.me(ct)
        if t in m.vis and m.bt[t] != T_ENEMY:
            m.eturret.pop(t, None)
            return False
        cs = self.counter_sentinel(ct, r, t)
        if cs:
            return cs
        healed = any(m.man(i, t) == 1 for i in m.ebot)
        nspk = sum(1 for j in m.nb8(t) if m.bk[j] == K_SPIKE and m.bt[j] == T_OWN)
        if self.adjacent(here, t):
            # two spikes beside it: 6 a round on it and 12 every 4 on each healer next to them; builder hits (2 for
            # 2 Ti) are lost against a healer's 4 a heal (dev b34 A: 46 hits on a healed sentinel)
            if nspk < 2 and ct.get_global_resources() >= ct.get_spike_cost() + 10:
                for v, d in m.nb4(here):
                    if m.cheb(v, t) == 1 and m.buildable(v) and v not in m.ebot and v not in m.obot \
                            and m.env[v] not in (E_TI, E_VOLT) and not self.cuts(v):
                        q = m.pos(v)
                        if ct.can_build_spike(q):
                            ct.build_spike(q)
                            self.mark(ct, "DEF.spike_by_turret", m.xy(v), "vs", m.xy(t))
                            log.dot(ct, q, (255, 0, 0))
                            return (t, J_DEF)
            p = m.pos(t)
            saving = ct.get_global_ammo() >= 30 and ct.get_global_resources() < ct.get_sentinel_cost() + 20
            if healed and nspk >= 1:
                return False                  # the spikes do it; this builder goes back to work
            if not saving and not healed and ct.can_fire(p):
                ct.fire(p)
                self.mark(ct, "DEF.hit", m.xy(t), "k=%d" % m.bk[t])
                return (t, J_DEF)
            if healed and ct.get_global_resources() < ct.get_spike_cost():
                return False
            return (t, J_DEF)
        if self.go(ct, self.stand_tiles(t)):
            return (t, J_DEF)
        return False

    def act_spike(self, ct, r, e):
        """Enemy spike by our pieces: our spike on the side tile (Chebyshev 1 of it and of its healer), our builder
        outside its reach; then heal ours until theirs is gone (user rulings 2026-12-02 00:2x #2, 02:4x #5)."""
        m = self.mem
        here = self.me(ct)
        if e in m.vis and not (m.bk[e] == K_SPIKE and m.bt[e] == T_ENEMY):
            m.eturret.pop(e, None)
            self.mark(ct, "DEF.spike_gone", m.xy(e))
            self.djob = None
            return False
        ours = [j for j in m.nb8(e) if m.bk[j] == K_SPIKE and m.bt[j] == T_OWN]
        if ours:
            s = ours[0]
            stand = self.stand_tiles(s, away_from=e)
            if here in stand:
                bid = m.bid.get(s)
                try:
                    if bid is not None and ct.get_hp(bid) < ct.get_max_hp(bid) and ct.can_heal(m.pos(s)):
                        ct.heal(m.pos(s))
                        self.mark(ct, "DEF.heal", m.xy(s))
                except Exception:
                    pass
                return (e, J_DEF)
            if stand and self.go(ct, stand):
                return (e, J_DEF)
            return (e, J_DEF)
        healers = [i for i in m.ebot if m.man(i, e) == 1]
        best, bscore, bstand = None, None, None
        for s in m.nb8(e):
            if not m.buildable(s) or s in m.ebot or s in m.obot or self.cuts(s):
                continue
            if m.env[s] in (E_TI, E_VOLT):
                continue
            stands = self.stand_tiles(s, away_from=e)
            stands = {v for v in stands if not any(m.cheb(v, j) <= 1 for j in m.eturret if m.eturret[j][0] == K_SPIKE)}
            if not stands:
                continue
            hit_h = sum(1 for h in healers if m.cheb(s, h) <= 1)
            dist = min(m.man(here, v) for v in stands)
            sc = (-hit_h, dist)
            if bscore is None or sc < bscore:
                best, bscore, bstand = s, sc, stands
        if best is None:
            return False
        if here in bstand:
            p = m.pos(best)
            if m.bk[best] == K_MINE and m.bt[best] == T_OWN and ct.can_destroy(p):
                ct.destroy(p)
            if ct.get_global_resources() >= ct.get_spike_cost() + self.reserve(ct, r) and ct.can_build_spike(p):
                ct.build_spike(p)
                self.mark(ct, "DEF.side_spike", m.xy(best), "vs", m.xy(e), "healers_hit=%d" % (-bscore[0]))
                log.dot(ct, p, (255, 0, 255))
            return (e, J_DEF)        # wait for titanium where we stand
        if self.go(ct, bstand):
            return (e, J_DEF)
        return False

    def act_bot(self, ct, r, e):
        """Enemy builder by our pieces: one spike beside it, on the side of what it would attack (user: stop the first
        rusher; spike when an enemy approaches)."""
        m = self.mem
        here = self.me(ct)
        for j in m.nb8(e):
            if m.bk[j] == K_SPIKE and m.bt[j] == T_OWN:
                return False
        if ct.get_global_resources() < ct.get_spike_cost():
            return False
        best_s, bsc, bst = None, None, None
        for s in m.nb8(e):
            if not m.buildable(s) or s in m.ebot or s in m.obot or s == here or self.cuts(s):
                continue
            if m.env[s] in (E_TI, E_VOLT):
                continue
            stands = self.stand_tiles(s)
            if not stands:
                continue
            guard = sum(1 for j in m.nb8(s) if m.bt[j] == T_OWN and m.bk[j] in (K_CONV, K_HARV, K_CORE))
            dist = min(m.man(here, v) for v in stands)
            sc = dist - 2 * min(guard, 3)
            if bsc is None or sc < bsc:
                best_s, bsc, bst = s, sc, stands
        if best_s is None:
            return False
        if here in bst:
            p = m.pos(best_s)
            if m.bk[best_s] == K_MINE and m.bt[best_s] == T_OWN and ct.can_destroy(p):
                ct.destroy(p)
            if ct.get_global_resources() >= ct.get_spike_cost() + self.reserve(ct, r) and ct.can_build_spike(p):
                ct.build_spike(p)
                self.mark(ct, "DEF.bot_spike", m.xy(best_s), "vs", m.xy(e))
                log.dot(ct, p, (255, 128, 0))
                return (e, J_DEF)
            return False
        if self.go(ct, bst):
            return (e, J_DEF)
        return False

    def counter_sentinel(self, ct, r, t):
        """An enemy sentinel / gunner by our pieces with our ammo in hand: our own sentinel on a tile whose line reaches
        it (5 straight, 4 diagonal: R-TUR-02; the line is not blocked: R-SEN-03), facing it. Once per target."""
        m = self.mem
        if m.bk[t] not in (K_SENT, K_GUN) or ct.get_global_ammo() < 30:
            return False
        # one of ours already aims at it?
        if self.ban.get(("cs", t), -1) > r:
            return False
        tx, ty = m.xy(t)
        here = self.me(ct)
        best, bsc, bstand, bdir = None, None, None, None
        for k, (dx, dy) in enumerate(D8):
            reach = 4 if dx and dy else 5
            for n in range(1, reach + 1):
                sx, sy = tx - dx * n, ty - dy * n
                if not m.inb(sx, sy):
                    break
                s = m.idx(sx, sy)
                if not m.buildable(s) or s in m.ebot or s in m.obot or s in self.danger or self.cuts(s):
                    continue
                if m.env[s] in (E_TI, E_VOLT):
                    continue
                stands = self.stand_tiles(s)
                if not stands:
                    continue
                dist = min(m.man(here, v) for v in stands)
                if bsc is None or dist < bsc:
                    best, bsc, bstand, bdir = s, dist, stands, DIR8[k]
        if best is None or bsc > 16:
            return False
        if here in bstand:
            p = m.pos(best)
            if ct.can_build_sentinel(p, bdir):
                ct.build_sentinel(p, bdir)
                self.ban[("cs", t)] = r + 40
                self.mark(ct, "HIT.sentinel", m.xy(best), "vs", m.xy(t))
                log.dot(ct, p, (128, 0, 255))
                return (t, J_DEF)
            return (t, J_DEF)          # in place: wait for the titanium
        if self.go(ct, bstand):
            return (t, J_DEF)
        return False

    # ================================================================ 5 repair
    def s_repair(self, ct, r):
        m = self.mem
        here = self.me(ct)
        cands = {}
        for i, (kind, d, rr) in m.broken.items():
            cands[i] = (kind, d)
        for kind, t, d in self.threats(r):
            if kind == TH_LINE and t not in cands and (t not in m.vis or m.bk[t] == K_NONE):
                cands[t] = ("c", d)
            elif kind == TH_HARV and t not in cands and (t not in m.vis or m.bk[t] == K_NONE):
                cands[t] = ("h", 0)
        if not cands:
            return False
        best, bd = None, 99
        for i, (kind, d) in cands.items():
            if m.spike_danger(i):
                continue                      # kill the enemy spike first, then rebuild (user F1 #3)
            if i in m.vis and m.bk[i] != K_NONE and not (m.bk[i] == K_MINE and m.bt[i] == T_OWN):
                if m.bt[i] == T_OWN and ((kind == "c" and m.bk[i] == K_CONV) or (kind == "h" and m.bk[i] == K_HARV)):
                    m.broken.pop(i, None)
                continue
            if self.ban.get(("fix", i), -1) > r:
                continue
            dd = m.man(here, i)
            if dd < bd:
                best, bd = i, dd
        if best is None or bd > 16:
            return False
        if self.busy_chain() and bd > 6:
            return False
        i = best
        kind, d = cands[i]
        p = m.pos(i)
        if self.adjacent(here, i):
            if m.bk[i] == K_MINE and m.bt[i] == T_OWN and ct.can_destroy(p):
                ct.destroy(p)
            ok = False
            if kind == "c":
                if ct.can_build_conveyor(p, CARD[d]):
                    ct.build_conveyor(p, CARD[d])
                    ok = True
            else:
                if ct.can_build_harvester(p):
                    ct.build_harvester(p)
                    ok = True
            if ok:
                m.broken.pop(i, None)
                self.fixed += 1
                self.board.clear_threat(ct, p.x, p.y)
                self.mark(ct, "FIX", kind, m.xy(i))
                return (i, J_FIX)
            if ct.get_global_resources() < 40:
                return (i, J_FIX)
            self.ban[("fix", i)] = r + 15
            return False
        stands = self.stand_tiles(i)
        if here == i:
            stands = self.stand_tiles(i)
        if self.go(ct, stands):
            return (i, J_FIX)
        self.ban[("fix", i)] = r + 10
        return False

    # ================================================================ 6 siege
    def core_line_list(self):
        """The lines into our core an enemy sentinel can use: (direction index, start tile c on the footprint) with the
        tiles at distance 1..6 out. A line whose first 2 tiles hold a wall is closed."""
        if getattr(self, "_clines", None) is not None:
            return self._clines
        m = self.mem
        foot = m.core_tiles(m.core)
        fset = set(foot)
        out = []
        for c in foot:
            cx, cy = m.xy(c)
            for k, (dx, dy) in enumerate(D8):
                x1, y1 = cx + dx, cy + dy
                if not m.inb(x1, y1) or m.idx(x1, y1) in fset:
                    continue
                tiles = []
                for n in range(1, 7):
                    x, y = cx + dx * n, cy + dy * n
                    if not m.inb(x, y):
                        break
                    tiles.append(m.idx(x, y))
                if len(tiles) >= 3:
                    out.append((k, c, tiles))
        self._clines = out
        return out

    def s_post(self, ct, r):
        """Our sentinel on a line into our core, two tiles out, facing out: an enemy sentinel has to stand on one of
        these lines to reach the core (5 straight / 4 diagonal, R-TUR-02) and ours reaches it first (v15 keeps 7-9 such
        sentinels round its core: dev b072). Only with titanium past the reserve and ammo in hand, lines toward the
        enemy first, at most 6."""
        if not POST_ON or r < 120 or not self.contact:
            return False
        m = self.mem
        if m.core is None or ct.get_global_ammo() < 50:
            return False
        cost = ct.get_sentinel_cost()
        if ct.get_global_resources() < cost + self.reserve(ct, r) + 40:
            return False
        lines = self.core_line_list()
        have = 0
        best, bsc, bdir = None, None, None
        ec = m.enemy_core_guess()
        here = self.me(ct)
        for k, c, tiles in lines:
            covered = False
            for t in tiles[:3]:
                if m.bk[t] == K_SENT and m.bt[t] == T_OWN:
                    covered = True
            if any(m.env[t] == 2 for t in tiles[:2]):
                continue
            if covered:
                have += 1
                continue
            for t in tiles[1:3]:
                if m.env[t] != E_EMPTY or not m.buildable(t) or t in m.ebot or t in m.obot or self.cuts(t):
                    continue
                if t in m.net:
                    continue
                st = self.stand_tiles(t)
                if not st:
                    continue
                dd = min(m.man(here, v) for v in st)
                sc = dd
                if ec is not None:
                    dx, dy = D8[k]
                    cx, cy = m.xy(c)
                    vx, vy = ec[0] - cx, ec[1] - cy
                    nrm = (vx * vx + vy * vy) ** 0.5 or 1.0
                    sc -= 8.0 * (dx * vx + dy * vy) / nrm / ((dx * dx + dy * dy) ** 0.5)
                if bsc is None or sc < bsc:
                    best, bsc, bdir = t, sc, DIR8[k]
                break
        if best is None or have >= 6:
            return False
        if here in self.stand_tiles(best):
            p = m.pos(best)
            if ct.can_build_sentinel(p, bdir):
                ct.build_sentinel(p, bdir)
                self.mark(ct, "POST.sentinel", m.xy(best), bdir.value, "have=%d" % have)
                log.dot(ct, p, (0, 128, 255))
            return (best, J_DEF)
        if self.go(ct, self.stand_tiles(best)):
            return (best, J_DEF)
        return False

    def s_pulse(self, ct, r):
        """No ore left to take and titanium in stock: destroy and build again a Ti harvester beside a receiver, one
        stack collected per build (docs/build-own-econ-plan-2026-12-02.md 1: how the copied orders end with ~0 stock;
        v15 ends b160 with 186 in stock and 36,490 collected, v16 with 21,977 and 21,880)."""
        n = self.pulse_need
        if not n:
            if self.djob is not None and self.djob.get("k") == "pulse":
                self.djob = None
            return False
        m = self.mem
        here = self.me(ct)
        job = self.djob if (self.djob is not None and self.djob.get("k") == "pulse") else None
        if job is None:
            taken = [m.idx(x, y) for (x, y, j) in self.board.claims(r, 2, self.slot) if j == J_PULSE and m.inb(x, y)]
            if len(taken) >= n:
                return False
            foot = set(m.core_tiles(m.core)) if m.core is not None else set()
            conn = m.connected()
            load, inlet = m.loads()
            best, bd = None, None
            for h in m.harv:
                if h in taken or h in m.broken or m.env[h] != E_TI:
                    continue
                if not (m.bk[h] == K_HARV and m.bt[h] == T_OWN):
                    continue
                rec = 0
                bad = False
                for v, d in m.nb4(h):
                    if v in foot:
                        rec = 2
                    elif v in conn:
                        if load.get(inlet.get(v), 9) <= 1:
                            rec = max(rec, 1)
                        else:
                            bad = True        # a shared line is full of other stacks: the first stack would wait
                if not rec or bad:
                    continue
                st = self.stand_tiles(h)
                if not st:
                    continue
                dd = min(m.man(here, v) for v in st) - 6 * rec
                if bd is None or dd < bd:
                    best, bd = h, dd
            if best is None:
                return False
            job = {"k": "pulse", "h": best, "t0": r}
            self.djob = job
            self.mark(ct, "PULSE.take", m.xy(best))
        h = job["h"]
        if m.env[h] != E_TI or (h in m.vis and m.bk[h] not in (K_HARV, K_NONE)):
            self.djob = None
            return False
        p = m.pos(h)
        if self.adjacent(here, h):
            cost = ct.get_harvester_cost()
            if ct.get_global_resources() < cost:
                return (h, J_PULSE)
            if m.bk[h] == K_HARV and m.bt[h] == T_OWN and ct.can_destroy(p):
                ct.destroy(p)
            if ct.can_build_harvester(p):
                ct.build_harvester(p)
                self.stats["pulse"] = self.stats.get("pulse", 0) + 1
                if self.stats["pulse"] % 50 == 1:
                    self.mark(ct, "PULSE.n", self.stats["pulse"], m.xy(h))
            return (h, J_PULSE)
        if self.go(ct, self.stand_tiles(h)):
            return (h, J_PULSE)
        self.djob = None
        return False

    def raider(self):
        return RAID_ON and self.idx is not None and self.idx % 4 == 1 and self.idx > 1

    def s_raid(self, ct, r):
        """One builder cuts the enemy economy: a spike where it reaches the most enemy harvesters and conveyors (it hits
        every enemy building on its 8 tiles with no enemy builder on them, R-SPK-03; a harvester has 30 HP, a conveyor
        20). v15 does this to us in every contact game (dev e25: our harvesters stop at ~6 while theirs reach 8-12)."""
        if not self.raider() or r < 40 or not self.contact or self.mem.core is None:
            return False
        m = self.mem
        here = self.me(ct)
        ec = m.enemy_core_guess()
        if ec is None:
            return False
        cost = ct.get_spike_cost()
        rich = ct.get_global_resources() >= cost + self.reserve(ct, r)
        job = self.djob if (self.djob is not None and self.djob.get("k") == "raid") else None
        if job is not None and (r - job["t0"] > 40 or not m.buildable(job["s"])):
            job = self.djob = None
        if job is None and rich:
            best, bsc = None, 0
            cands = set()
            for i, (k, rr) in m.ebuild.items():
                if k in (K_HARV, K_CONV) and r - rr < 60:
                    cands.update(m.nb8(i))
            for t in cands:
                if not m.buildable(t) or t in m.ebot or t in m.obot or t in self.danger or m.env[t] == E_UNK:
                    continue
                if m.env[t] in (E_TI, E_VOLT) or m.core_cheb(t, ec) <= 1:
                    continue
                n = 0
                for j in m.nb8(t):
                    if m.bt[j] == T_ENEMY and m.bk[j] == K_HARV:
                        n += 3
                    elif m.bt[j] == T_ENEMY and m.bk[j] == K_CONV:
                        n += 1
                    elif m.bt[j] == T_OWN and m.bk[j] == K_SPIKE:
                        n -= 5
                if n < 3:
                    continue
                st = self.stand_tiles(t)
                if not st:
                    continue
                sc = n * 3 - min(m.man(here, v) for v in st)
                if best is None or sc > bsc:
                    best, bsc = t, sc
            if best is not None:
                job = self.djob = {"k": "raid", "s": best, "t0": r}
                self.mark(ct, "RAID.pick", m.xy(best), "score=%d" % bsc)
        if job is not None:
            t = job["s"]
            st = self.stand_tiles(t)
            if here in st:
                p = m.pos(t)
                if rich and ct.can_build_spike(p):
                    ct.build_spike(p)
                    self.mark(ct, "RAID.spike", m.xy(t))
                    log.dot(ct, p, (255, 255, 0))
                    self.djob = None
                return (t, J_SIEGE)
            if st and self.go(ct, st):
                return (t, J_SIEGE)
            self.djob = None
            return False
        # walk toward the enemy side to find their lines (through the middle)
        goals = set()
        cx, cy = m.core
        for i in m.vis:
            if m.walkable(i) and i not in self.danger and m.core_d2(i, ec) < m.core_d2(i, m.core) \
                    and m.core_cheb(i, ec) >= 4:
                goals.add(i)
        if not goals:
            ex, ey = ec
            mx, my = (cx + ex) // 2, (cy + ey) // 2
            if m.inb(mx, my):
                goals = {m.idx(mx, my)}
        if goals and self.go(ct, goals):
            return (here, J_SIEGE)
        return False

    def guard(self):
        return self.idx is not None and self.idx % 4 == 3

    def siege_member(self):
        return self.phase == SIEGE and self.idx is not None and self.idx % 2 == 0

    def siege_tiles(self, ec):
        """Tiles on a line into the enemy core within a sentinel's reach (5 straight, 4 diagonal: R-TUR-02), with the
        direction a sentinel there faces. Farther tiles first (out of the enemy ring's spikes)."""
        m = self.mem
        foot = set(m.core_tiles(ec))
        out = {}
        for c in foot:
            cx, cy = m.xy(c)
            for k, (dx, dy) in enumerate(D8):
                reach = 4 if dx and dy else 5
                for n in range(2, reach + 1):
                    x, y = cx - dx * n, cy - dy * n
                    if not m.inb(x, y):
                        break
                    t = m.idx(x, y)
                    if t in foot:
                        continue
                    if t not in out or out[t][1] < n:
                        out[t] = (DIR8[k], n)
        return out

    def s_siege(self, ct, r):
        """SIEGE stance, siege builders: sentinels on the enemy core's lines, healed by us (the RUSHT / v15 strike form
        that beat our defence in every dev game; docs/build-v16-2026-12-02.md 4.3)."""
        if not self.siege_member():
            return False
        m = self.mem
        here = self.me(ct)
        ec = m.enemy_core_guess()
        if ec is None:
            return False
        ectiles = set(m.core_tiles(ec))
        # 1 heal a hurt own sentinel / spike next to us (by the enemy core only)
        for v, d in m.nb4(here):
            if m.bt[v] == T_OWN and m.bk[v] in (K_SENT, K_SPIKE) and m.core_cheb(v, ec) <= 7:
                bid = m.bid.get(v)
                try:
                    if bid is not None and ct.get_hp(bid) < ct.get_max_hp(bid) and ct.can_heal(m.pos(v)):
                        ct.heal(m.pos(v))
                        self.mark(ct, "SIEGE.heal", m.xy(v))
                        return (v, J_SIEGE)
                except Exception:
                    pass
        # 2 a sentinel on a core line
        tiles = self.siege_tiles(ec)
        mine = [t for t in tiles if m.bk[t] == K_SENT and m.bt[t] == T_OWN]
        if len(mine) < 6:
            best, bsc, bst = None, None, None
            for t, (fd, n) in tiles.items():
                if m.env[t] == E_UNK or not m.buildable(t) or t in m.ebot or t in m.obot or t in self.danger:
                    continue
                if m.env[t] in (E_TI, E_VOLT):
                    continue
                stands = self.stand_tiles(t)
                if not stands:
                    continue
                dist = min(m.man(here, v) for v in stands)
                sc = dist - 4 * n
                if bsc is None or sc < bsc:
                    best, bsc, bst = t, sc, stands
            if best is not None:
                fd = tiles[best][0]
                if here in bst:
                    p = m.pos(best)
                    if m.bk[best] == K_MINE and m.bt[best] == T_OWN and ct.can_destroy(p):
                        ct.destroy(p)
                    if ct.can_build_sentinel(p, fd):
                        ct.build_sentinel(p, fd)
                        self.mark(ct, "SIEGE.sentinel", m.xy(best), fd.value)
                        log.dot(ct, p, (0, 255, 255))
                    return (best, J_SIEGE)
                if self.go(ct, bst):
                    return (best, J_SIEGE)
        # 3 stay by our sentinels (to heal them) or walk toward the enemy core
        if mine:
            stands = set()
            for t in mine:
                stands |= self.stand_tiles(t)
            if here in stands:
                return (here, J_SIEGE)
            if self.go(ct, stands):
                return (here, J_SIEGE)
        goals = set()
        for t, (fd, n) in tiles.items():
            if n >= 4 and m.walkable(t) and t not in self.danger:
                goals.add(t)
        if not goals:
            for t in ectiles:
                for v, d in m.nb4(t):
                    if v not in ectiles:
                        goals.add(v)
        if self.go(ct, goals):
            return (here, J_SIEGE)
        return False

    # ================================================================ 7 economy
    def s_econ(self, ct, r):
        m = self.mem
        here = self.me(ct)
        job = self.job
        if job is not None and job["k"] != "ore":
            self.job = job = None
        if job is None:
            job = self.pick_ore(ct, r)
            if job is None:
                return False
            self.job = job
        o = job["o"]
        p = m.pos(o)
        # ---- harvester
        if not job["h"]:
            if m.bk[o] == K_HARV and m.bt[o] == T_OWN:
                job["h"] = True
            elif m.bk[o] != K_NONE or m.spike_danger(o) or (o in m.ebot):
                self.drop(ct, r, "taken")
                return False
            elif r - job["t0"] > 60:
                self.drop(ct, r, "slow")
                return False
            else:
                if self.adjacent(here, o):
                    if ct.get_global_resources() < ct.get_harvester_cost() + self.reserve(ct, r):
                        return (o, J_ORE)        # titanium kept for the answer to a turret on our core
                    if ct.can_build_harvester(p):
                        ct.build_harvester(p)
                        m.harv.add(o)
                        job["h"] = True
                        self.mark(ct, "ECON.harv", m.xy(o), "L=%d" % job["L"])
                        return (o, J_ORE)
                    return (o, J_ORE)            # wait for titanium beside the ore
                stands = self.stand_tiles(o)
                if self.go(ct, stands):
                    return (o, J_ORE)
                job["fail"] = job.get("fail", 0) + 1
                if job["fail"] > 4:
                    self.drop(ct, r, "unreachable")
                return (o, J_ORE)
        # ---- chain
        if job.get("path") is None:
            self.plan_chain(job)
        path = job["path"]
        while path:
            t, d = path[0]
            if m.bk[t] == K_CONV and m.bt[t] == T_OWN and m.bdir[t] == d + 1:
                path.pop(0)
                continue
            break
        if not path:
            if not self.linked(o) and job.get("verify", 0) < 3:
                job["verify"] = job.get("verify", 0) + 1
                job["path"] = None
                self.mark(ct, "ECON.relink", m.xy(o))
                return (o, J_ORE)
            self.mark(ct, "ECON.linked", m.xy(o))
            self.job = None
            return (o, J_ORE)
        t, d = path[0]
        if m.bk[t] != K_NONE and not (m.bk[t] == K_MINE and m.bt[t] == T_OWN) and \
                not (m.bk[t] == K_CONV and m.bt[t] == T_OWN):
            job["path"] = None
            job["replan"] = job.get("replan", 0) + 1
            if job["replan"] > 5:
                self.drop(ct, r, "blocked")
            return (o, J_ORE)
        if m.spike_danger(t):
            job["path"] = None
            return (o, J_ORE)
        q = m.pos(t)
        if self.adjacent(here, t):
            if m.bt[t] == T_OWN and m.bk[t] in (K_MINE, K_CONV) and ct.can_destroy(q):
                ct.destroy(q)
            if ct.get_global_resources() >= ct.get_conveyor_cost() + self.reserve(ct, r) and \
                    ct.can_build_conveyor(q, CARD[d]):
                ct.build_conveyor(q, CARD[d])
                m.net[t] = d
                path.pop(0)
                return (o, J_ORE)
            return (o, J_ORE)
        # stand on the next tile of the chain when we can (we walk home while building)
        dx, dy = CD[d]
        nxt = t + dy * m.W + dx
        stands = self.stand_tiles(t)
        if nxt in stands:
            pref = {nxt}
            if self.go(ct, pref):
                return (o, J_ORE)
        if self.go(ct, stands):
            return (o, J_ORE)
        job["fail"] = job.get("fail", 0) + 1
        if job["fail"] > 8:
            job["path"] = None
            job["fail"] = 0
        return (o, J_ORE)

    def linked(self, o):
        """Harvester tile o touches the core or a conveyor whose arrows reach the core (as remembered)."""
        m = self.mem
        conn = m.connected()
        foot = set(m.core_tiles(m.core)) if m.core is not None else set()
        for v, d in m.nb4(o):
            if v in foot or v in conn:
                return True
        return False

    def drop(self, ct, r, why):
        j = self.job
        if j is not None and j["k"] == "ore":
            self.ban[("ore", j["o"])] = r + 80
            self.mark(ct, "ECON.drop", self.mem.xy(j["o"]), why)
        self.job = None

    def plan_chain(self, job):
        m = self.mem
        field = nav.chain_field(m, 40, self.danger)
        L, start = nav.ore_cost(m, field, job["o"])
        if start is None or L >= nav.INF:
            job["path"] = []
            return
        job["path"] = nav.chain_path(m, field, start)

    def pick_ore(self, ct, r):
        m = self.mem
        if m.core is None:
            return None
        here = self.me(ct)
        claimed = set()
        for (x, y, j) in self.board.claims(r, 3, self.slot):
            if j == J_ORE and m.inb(x, y):
                claimed.add(m.idx(x, y))
        cands = []
        ec = m.enemy_core_guess()
        for o in m.ore:
            if m.bk[o] != K_NONE or o in claimed or self.ban.get(("ore", o), -1) > r:
                continue
            if m.spike_danger(o):
                continue
            if ec is not None and m.ecore is not None:
                if m.core_d2(o, ec) < m.core_d2(o, m.core) * 0.6:
                    continue
            cands.append(o)
        if not cands:
            return None
        field = nav.chain_field(m, 40, self.danger)
        nvolt = sum(1 for h in m.harv if m.env[h] == E_VOLT and h not in m.broken)
        ammo = ct.get_global_ammo() + 2 * ct.get_global_voltium()
        best, bsc, bL = None, None, 0
        for o in cands:
            L, start = nav.ore_cost(m, field, o)
            if L >= nav.INF:
                continue
            vpen = -6 if (nvolt < 2 and ammo < 200) else 12 if ammo < 300 else 30
            sc = 3 * L + m.man(here, o) + m.core_cheb(o, m.core) + (vpen if m.env[o] == E_VOLT else 0)
            if ec is not None and m.core_d2(o, ec) < m.core_d2(o, m.core):
                sc += 8
            if bsc is None or sc < bsc:
                best, bsc, bL = o, sc, L
        if best is None:
            return None
        self.mark(ct, "ECON.pick", m.xy(best), "L=%d" % bL, "sc=%d" % bsc)
        return {"k": "ore", "o": best, "h": False, "path": None, "t0": r, "L": bL}

    # ================================================================ 8 holes
    def s_deny(self, ct, r):
        """Mines on the tiles from which an enemy sentinel would reach our core, before more economy: the sentinel
        squads of v15 / RUSHT killed our core by r75-r160 from such tiles (dev games, docs/build-v16-2026-12-02.md 5)."""
        if not DENY_ON:
            return False
        if r < 6 or (self.job is not None and self.job["k"] == "ore" and self.job.get("h")):
            return False
        m = self.mem
        if m.core is None:
            return False
        if sum(1 for (x, y, j) in self.board.claims(r, 2, self.slot) if j == J_MINE) >= 2:
            if not (self.job is not None and self.job["k"] == "hole"):
                return False
        return self.holes(ct, r, True)

    def s_holes(self, ct, r):
        if self.phase == OPEN or r < 150:
            return False
        return self.holes(ct, r, False)

    def holes(self, ct, r, lines_only):
        m = self.mem
        if m.core is None:
            return False
        cost = ct.get_mine_cost()
        if ct.get_global_resources() < cost + max(25 if lines_only else 300, self.reserve(ct, r)):
            return False
        if not lines_only and sum(1 for i in m.vis if m.bk[i] == K_MINE and m.bt[i] == T_OWN) >= 8:
            return False
        here = self.me(ct)
        job = self.job
        if job is not None and job["k"] == "hole":
            t = job["t"]
            if not self.hole_ok(t) or r - job["t0"] > 25:
                self.job = None
            else:
                return self.do_hole(ct, r, t)
        best, bd = None, 99
        seen = set()
        cands = []
        ec = m.enemy_core_guess()
        base = (m.core_d2(m.core_tiles(m.core)[0], ec) ** 0.5) if ec is not None else 0
        for t in self.fence(r):
            w = -100
            if ec is not None:
                w += 0.5 * (m.core_d2(t, ec) ** 0.5)
            cands.append((t, w))
        for t in self.core_lines():
            cc = m.core_cheb(t, m.core)
            if cc < 2:
                continue
            w = 5 - cc
            if ec is not None:
                w += 1.0 * ((m.core_d2(t, ec) ** 0.5) - base)
            cands.append((t, w))
        if not lines_only:
            conn = m.connected()
            anchors = [h for h in m.harv if h not in m.broken and any(v in conn for v, d in m.nb4(h))
                       and m.core_cheb(h, m.core) <= 6]
            for a in anchors:
                for t in m.nb8(a):
                    cands.append((t, 6))
        for t, w in cands:
            if t in seen:
                continue
            seen.add(t)
            if not self.hole_ok(t):
                continue
            if self.ban.get(("hole", t), -1) > r:
                continue
            dd = m.man(here, t) + w
            if dd < bd:
                best, bd = t, dd
        if best is None or bd > 30:
            return False
        claimed = [(x, y) for (x, y, j) in self.board.claims(r, 2, self.slot) if j == J_MINE]
        if m.xy(best) in claimed:
            return False
        self.job = {"k": "hole", "t": best, "t0": r}
        return self.do_hole(ct, r, best)

    def core_lines(self):
        """Tiles from which an enemy sentinel (5 straight, 4 diagonal: R-TUR-02) or gunner reaches our core. Our mine
        there stops any enemy build on the tile (R-MIN-07) and kills a builder that steps on it (R-MIN-06)."""
        if getattr(self, "_lines", None) is not None:
            return self._lines
        m = self.mem
        foot = set(m.core_tiles(m.core))
        out = set()
        for c in foot:
            cx, cy = m.xy(c)
            for dx, dy in D8:
                reach = 4 if dx and dy else 5
                for n in range(1, reach + 1):
                    x, y = cx + dx * n, cy + dy * n
                    if not m.inb(x, y):
                        break
                    t = m.idx(x, y)
                    if t not in foot:
                        out.add(t)
        self._lines = out
        return out

    def fence(self, r):
        """The narrowest walking layer around our core: tiles at walking distance k (3..7) from the core all cut every
        walk into it. Mines there kill builders on their way in (R-MIN-06) and stop builds on those tiles (R-MIN-07).
        User ruling 2026-12-02 (find chokes from the map graph and hold them first). Recomputed every 15 rounds from
        this builder's own map; unknown tiles count as open."""
        if getattr(self, "_fence_r", -100) > r - 15:
            return self._fence
        self._fence_r = r
        self._fence = []
        m = self.mem
        if m.core is None:
            return self._fence
        from collections import deque
        foot = set(m.core_tiles(m.core))
        dist = {}
        dq = deque()
        for f in foot:
            for v, d in m.nb4(f):
                if v not in foot and v not in dist and self.fwalk(v):
                    dist[v] = 1
                    dq.append(v)
        while dq:
            u = dq.popleft()
            if dist[u] >= 9:
                continue
            for v, d in m.nb4(u):
                if v not in dist and v not in foot and self.fwalk(v):
                    dist[v] = dist[u] + 1
                    dq.append(v)
        layers = {}
        for t, k in dist.items():
            layers.setdefault(k, []).append(t)
        best, bk = None, None
        for k in range(3, 8):
            L = layers.get(k)
            if not L or not layers.get(k + 1):
                continue
            n = len(L) + sum(1 for t in L if m.env[t] == E_UNK)
            if best is None or n <= best:
                best, bk = n, k
        if bk is None or best > 10:
            return self._fence
        self._fence = [t for t in layers[bk] if m.env[t] == E_EMPTY]
        self.mark(self._ct, "FENCE", "k=%d" % bk, "n=%d" % len(layers[bk]), "mines=%d" % len(self._fence))
        return self._fence

    def fwalk(self, v):
        m = self.mem
        e = m.env[v]
        if e == 2 or e == 5:
            return False
        k = m.bk[v]
        return k in (K_NONE, K_CONV, 3) or (k == K_MINE)

    def hole_ok(self, t):
        m = self.mem
        if m.env[t] != E_EMPTY or m.bk[t] != K_NONE:
            return False
        if t in m.net or t in m.broken or t in self.danger:
            return False
        if t in m.ebot or t in m.obot:
            return False
        return True

    def do_hole(self, ct, r, t):
        m = self.mem
        here = self.me(ct)
        p = m.pos(t)
        if self.adjacent(here, t):
            if ct.can_build_mine(p):
                ct.build_mine(p)
                self.mark(ct, "HOLE.mine", m.xy(t))
                self.job = None
                return (t, J_MINE)
            self.ban[("hole", t)] = r + 40
            self.job = None
            return False
        stands = self.stand_tiles(t)
        if here == t:
            stands = {v for v in stands}
        if self.go(ct, stands):
            return (t, J_MINE)
        self.ban[("hole", t)] = r + 30
        self.job = None
        return False

    # ================================================================ 9 explore / idle
    def s_explore(self, ct, r):
        m = self.mem
        here = self.me(ct)
        tgt = self.expl
        if tgt is not None and (m.env[tgt[0]] != E_UNK or r - tgt[1] > 25):
            tgt = None
        if tgt is None:
            dist = nav.walk_dist_field(m, here, 2500, self.danger)
            ang = (self.idx or 1) * GOLDEN
            import math
            ux, uy = math.cos(ang), math.sin(ang)
            cx, cy = m.core if m.core is not None else m.xy(here)
            best, bsc = None, None
            W = m.W
            for v, dv in dist.items():
                if dv == 0:
                    continue
                vx, vy = v % W, v // W
                unk = 0
                for dx, dy in CD:
                    nx, ny = vx + dx * 2, vy + dy * 2
                    if 0 <= nx < W and 0 <= ny < m.H and m.env[ny * W + nx] == E_UNK:
                        unk += 1
                if not unk:
                    continue
                rx, ry = vx - cx, vy - cy
                n = (rx * rx + ry * ry) ** 0.5 or 1.0
                sc = dv - 4.0 * (rx * ux + ry * uy) / n - unk
                if bsc is None or sc < bsc:
                    best, bsc = v, sc
            if best is None:
                return False
            tgt = (best, r)
            self.expl = tgt
        if self.go(ct, {tgt[0]}):
            return (tgt[0], 0)
        self.expl = None
        return False

    def s_retire(self, ct, r):
        """Nothing to do for 30 rounds where no enemy can reach us (an uncrossable pit) or late in the game: the builder
        leaves (self_destruct takes its +20% off the cost scale at once, R-SCALE-06), so pulses and repairs cost less.
        Two builders always stay."""
        if self.idle_n < 30:
            return False
        island = self.mem.pit is not None and not getattr(self, "_crossable", True)
        if not (island or r >= 800):
            return False
        if self.board.alive_claims(r) <= 2 or self.home or self.heal_need:
            return False
        self.mark(ct, "RETIRE", "idle=%d" % self.idle_n)
        ct.self_destruct()
        return True

    def s_idle(self, ct, r):
        """Nothing to do: wait near the core on a conveyor-free spot (a body there protects nothing; keep moving out of
        the spawn ring so spawns are not blocked)."""
        m = self.mem
        here = self.me(ct)
        if m.core is None:
            return
        if self.home:
            goals = set()
            for kind, t, d in self.threats(r):
                if kind in (TH_BOT, TH_TURRET, TH_SPIKE, TH_WALL) and m.core_cheb(t, m.core) <= 8:
                    goals.update(self.stand_tiles(t))
            if goals and self.go(ct, goals):
                return
        if m.core_cheb(here, m.core) <= 1:
            goals = set()
            for i in m.vis:
                if m.walkable(i) and 2 <= m.core_cheb(i, m.core) <= 3 and i not in self.danger:
                    goals.add(i)
            self.go(ct, goals)
