"""Defence domain of the v16 builder (DefenseMixin): threats on our pieces, the core and the core lines.
Owned store use: threat slots 3-7 (written by report() in builder.py and by the core), claim jobs J_DEF / J_HEAL /
J_MINE. Titanium: reserve() is the defence share every other domain leaves in the stock. Order in the chain:
s_safety, s_healcore, s_defend (and later s_deny, s_post, s_holes). docs/build-v16-2026-12-02.md 7."""
from fcode import EntityType  # noqa: F401

import log  # noqa: F401
import nav  # noqa: F401
from const import *  # noqa: F401,F403

# deny mines (choke fence + core lines): off. Dev games: 11-20 mines by r40-120 took the titanium the economy needed
# (b101 A vs CUTT r120: 20 mines, 5 harvesters, 290 collected against 8 harvesters, 880) and v15 finds mines.
DENY_ON = False
# sentinel posts on our core lines: off. Dev set e25 -> e27 (posts on): 8 games lost that were won, 1 won (titanium
# and cost scale taken from the economy and the counter-sentinel reserve).
POST_ON = False
# the sentinel lever (band intercept + spikes beside a core-line sentinel first, main session 2026-12-03): off.
# Seed-2 pairs e33 -> e36: +8 -8; first core-line turret killed 41/63 -> 39/67, mean 19 -> 16 rounds.
LEVER = False
# spikes beside a core-line sentinel when our own sentinel cannot answer (no ammo / Ti below its price): trial
# the counter-sentinel reserve from r35 once the core has seen an enemy (loss log e33: 10 no-ti losses at r50-75)
RESERVE_EARLY = False   # seed-2 pairs vs e33: +3 -4 (17-79): not accepted
# enemy spikes anywhere on our half are threats for builders without an economy job (b072 A seed 2 r600: 12 enemy
# spikes round our base, 3 harvesters, 12 builders): trial
HALF_SPIKES = False   # vs base e41 (40-56): +3 -4: not accepted
# give up hitting an enemy building whose HP does not drop in 12 rounds (econ request 2026-12-03): trial
HIT_CAP = False
# sectors: each home builder watches and answers its own part of our side (user ruling 2026-12-02 17:xx)
SECTORS = False
FALLBACK_SPIKE = False   # vs R1 base e41 (40-56): +4 -3 (41-55): not accepted

class DefenseMixin:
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
    # ================================================================ sectors (user ruling 2026-12-02 17:xx)
    def sector_update(self, ct, r):
        """Home builders split our side into sectors, one each, by walking distance from one post per sector (Voronoi
        on the movement graph). Posts: k directions spread from the enemy's direction, about R tiles out from our core,
        on a walkable tile. Rank = order of the fresh claim slots of the home builders (all read the same store), so
        builders agree on k and their index without talking. Recomputed every 10 rounds or when k / rank change."""
        m = self.mem
        self.sec_i = None
        if not SECTORS or m.core is None or self.siege_member() or self.raider():
            return
        home = sorted(k for (k, j) in self.board.claim_slots(r) if j != J_SIEGE and k != self.slot)
        slots = sorted(home + [self.slot])
        k = len(slots)
        i = slots.index(self.slot)
        key = (k, i)
        if getattr(self, "_sec_key", None) == key and r - getattr(self, "_sec_r", -99) < 10:
            self.sec_i = i
            return
        import math
        from collections import deque
        ec = m.enemy_core_guess()
        cx, cy = m.core[0] + 0.5, m.core[1] + 0.5
        a0 = math.atan2((ec[1] + 0.5 - cy), (ec[0] + 0.5 - cx)) if ec is not None else 0.0
        R = 4 if m.W * m.H < 600 else 5
        posts = []
        for j in range(k):
            a = a0 + 2 * math.pi * j / k
            tx, ty = cx + R * math.cos(a), cy + R * math.sin(a)
            best, bd = None, None
            for yy in range(max(0, int(ty) - 3), min(m.H, int(ty) + 4)):
                for xx in range(max(0, int(tx) - 3), min(m.W, int(tx) + 4)):
                    t = m.idx(xx, yy)
                    if not m.walkable(t) or m.core_cheb(t, m.core) < 2:
                        continue
                    d = (xx + 0.5 - tx) ** 2 + (yy + 0.5 - ty) ** 2
                    if bd is None or d < bd:
                        best, bd = t, d
            if best is None:
                best = m.idx(min(m.W - 1, max(0, int(tx))), min(m.H - 1, max(0, int(ty))))
            posts.append(best)
        owner = {}
        dq = deque()
        for j, p in enumerate(posts):
            if p not in owner:
                owner[p] = j
                dq.append((p, 0))
        while dq:
            u, du = dq.popleft()
            if du >= 25:
                continue
            for v, d in m.nb4(u):
                if v in owner or not (m.walkable(v) or m.bt[v] == T_OWN):
                    continue
                if ec is not None and m.core_d2(v, ec) < m.core_d2(v, m.core):
                    continue
                owner[v] = owner[u]
                dq.append((v, du + 1))
        self.sec_owner, self.sec_posts, self.sec_k, self.sec_i = owner, posts, k, i
        self._sec_key, self._sec_r = key, r
        if getattr(self, "_sec_marked", None) != key:
            self._sec_marked = key
            self.mark(ct, "SECT", "k=%d" % k, "i=%d" % i, "post=%s" % (m.xy(posts[i]),), "tiles=%d" % sum(
                1 for v in owner.values() if v == i))

    def sec_of(self, t):
        if not SECTORS or getattr(self, "sec_i", None) is None:
            return None
        m = self.mem
        o = self.sec_owner.get(t)
        if o is None:
            # a tile off the walked field (a building, unknown): the sector of its nearest owned neighbour
            for v in m.nb8(t):
                o = self.sec_owner.get(v)
                if o is not None:
                    break
        return o

    def s_watch(self, ct, r):
        """Quiet times: the home builder waits at its post (a watch tower that also works)."""
        if not SECTORS or getattr(self, "sec_i", None) is None or r < 40:
            return False
        m = self.mem
        here = self.me(ct)
        post = self.sec_posts[self.sec_i]
        if m.man(here, post) <= 2:
            return False
        goals = {post} | {v for v, d in m.nb4(post) if m.walkable(v)}
        if self.go(ct, goals):
            self.stats["watch"] = self.stats.get("watch", 0) + 1
            return True
        return False

    def s_safety(self, ct, r):
        self.sector_update(ct, r)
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
        if r < 80 and self.alarm < 100 and not (RESERVE_EARLY and r >= 35 and self.contact):
            return 0
        # from r80 the price of one counter-sentinel always stays in the stock (dev b072 B vs v15: 17 harvesters to
        # 9 and ahead on titanium, lost at r246 to two healed sentinels with 122 Ti in hand against a 138 sentinel)
        return min(220, ct.get_sentinel_cost() + 10)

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
                elif HALF_SPIKES and self.our_half(i):
                    add(i, "spike", 20)      # an enemy spike holding our half of the map (b072 A r600: 12 of them)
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
        band = self.band() if LEVER else set()
        for i in m.ebot:
            if SECTORS and self.sec_of(i) is not None and (self.near_assets(i, assets, 3) or self.near_core(i, 6)):
                add(i, "bot", 40)            # an enemy builder by our pieces on our side: its sector owner watches it
            if self.near_core(i, 2):
                add(i, "bot", 55)
            elif i in band:
                add(i, "bot", 75)        # a sentinel built next to it would reach our core (dev: 60/60 core losses)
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
            elif kind == TH_BOT and LEVER and t in self.band():
                add(t, "bot", 70)
        return [(u, t, kind) for t, (u, kind) in out.items()]

    CAP = {"spike": 2, "turret": 3, "wall": 2, "bot": 1}

    def our_half(self, i):
        m = self.mem
        ec = m.enemy_core_guess()
        if m.core is None or ec is None:
            return False
        return m.core_d2(i, m.core) < m.core_d2(i, ec)

    def band(self):
        """Tiles from which an enemy builder could build a sentinel that reaches our core: within Chebyshev 1 of a
        core-line tile (R-TUR-02: 5 straight / 4 diagonal). Cached."""
        if getattr(self, "_band", None) is not None:
            return self._band
        m = self.mem
        if m.core is None:
            return set()
        out = set()
        for t in self.core_lines():
            out.add(t)
            out.update(m.nb8(t))
        foot = set(m.core_tiles(m.core))
        self._band = out - foot
        return self._band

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
            if SECTORS and getattr(self, "sec_i", None) is not None:
                o = self.sec_of(t)
                if o == self.sec_i:
                    if dd <= 30:
                        sc = u + 30 - dd + (15 if t == cur else 0)       # my sector: I answer, at once
                        if bsc is None or sc > bsc:
                            best, bsc, bk = t, sc, kind
                    continue
                if o is not None and u < 100 and dd > 3:
                    # another owner's sector: help only when one builder is not enough there (a turret, or 2+ intruders)
                    nb = sum(1 for e in m.ebot if self.sec_of(e) == o)
                    if kind != "turret" and nb < 2:
                        continue
            # roles: the guard answers every threat; the others only threats on the core or within 5 tiles (dev game
            # b151 B vs v15: all builders in spike fights, 1-3 harvesters for 250 rounds against 12)
            free = HALF_SPIKES and self.job is None and not self.busy_chain()
            if not self.guard() and not free and u < 55 and dd > 5:
                continue
            cap = 5 if u >= 100 else self.CAP.get(kind, 2)
            if t != cur and sum(1 for c in dclaims if m.cheb(c, t) <= 2) >= cap:
                continue
            if kind == "wall" and self.ban.get(("hit", t), -1) > r:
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
            # a target healed as fast as we hit it is a Ti sink (econ request: b214 B vs CUTT, ~900 rounds of hits on a
            # healed enemy harvester, 50 Ti collected): give it up for 150 rounds when its HP has not dropped in 12
            bid = m.bid.get(t)
            if HIT_CAP and bid is not None:
                try:
                    hp = ct.get_hp(bid)
                except Exception:
                    hp = None
                h = getattr(self, "_hitlog", None)
                if h is None:
                    h = self._hitlog = {}
                if hp is not None:
                    r0, hp0 = h.get(t, (r, hp))
                    if t not in h or hp < hp0:
                        h[t] = (r, hp)
                    elif r - r0 >= 12:
                        self.ban[("hit", t)] = r + 150
                        h.pop(t, None)
                        self.mark(ct, "DEF.hit_giveup", m.xy(t), "hp=%d" % hp)
                        self.djob = None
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
        if m.bk[t] in (K_SENT, K_GUN) and self.hits_core(t, m.bk[t]):
            # spikes first when our sentinel cannot answer: no ammo, or titanium below a sentinel (loss log e33:
            # 10 + 10 losses where the counter-sentinel never came and its builder waited by an empty tile)
            no_cs = ct.get_global_ammo() < 30 or ct.get_global_resources() < ct.get_sentinel_cost()
            if LEVER or (FALLBACK_SPIKE and no_cs):
                sp = self.spike_beside(ct, r, t)
                if sp:
                    return sp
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

    def spike_beside(self, ct, r, t):
        """Up to two of our spikes on tiles touching an enemy turret that reaches our core, preferring tiles that also
        touch its healers (a spike hits all 8 neighbours for 12: R-SPK-03; sentinel 40 HP); our builder stands on any
        free tile next to the spike tile. Ammo is not needed. Only when a stand tile is within 8 steps."""
        m = self.mem
        here = self.me(ct)
        if sum(1 for j in m.nb8(t) if m.bk[j] == K_SPIKE and m.bt[j] == T_OWN) >= 2:
            return False
        if ct.get_global_resources() < ct.get_spike_cost():
            return False
        healers = [i for i in m.ebot if m.cheb(i, t) <= 1]
        best, bsc, bst = None, None, None
        for s2 in m.nb8(t):
            if not m.buildable(s2) or s2 in m.ebot or s2 in m.obot or self.cuts(s2):
                continue
            if m.env[s2] in (E_TI, E_VOLT):
                continue
            st = self.stand_tiles(s2)
            if not st:
                continue
            dd = min(m.man(here, v) for v in st)
            if dd > 8:
                continue
            sc = dd - 3 * sum(1 for h in healers if m.cheb(h, s2) <= 1)
            if bsc is None or sc < bsc:
                best, bsc, bst = s2, sc, st
        if best is None:
            return False
        if here in bst:
            p = m.pos(best)
            if m.bk[best] == K_MINE and m.bt[best] == T_OWN and ct.can_destroy(p):
                ct.destroy(p)
            if ct.can_build_spike(p):
                ct.build_spike(p)
                self.mark(ct, "DEF.spike_by_turret", m.xy(best), "vs", m.xy(t), "healers=%d" % len(healers))
                log.dot(ct, p, (255, 0, 0))
            return (t, J_DEF)
        if self.go(ct, bst):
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
        if SECTORS:
            # a moving intruder is shadowed (a spike would land behind it); one that stops (to build) gets the spike
            eid = m.ebot.get(e)
            ep = getattr(self, "_epos", None)
            if ep is None:
                ep = self._epos = {}
            prev = ep.get(eid)
            ep[eid] = (e, r)
            if prev is None or prev[0] != e or r - prev[1] > 1:
                near = {v for v in m.nb8(e) if m.walkable(v) and v not in self.danger}
                if here in near or m.cheb(here, e) <= 2:
                    return (e, J_DEF)
                if near and self.go(ct, near):
                    return (e, J_DEF)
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
            keep = 0 if (LEVER and e in self.band()) else self.reserve(ct, r)
            if ct.get_global_resources() >= ct.get_spike_cost() + keep and ct.can_build_spike(p):
                ct.build_spike(p)
                self.mark(ct, "DEF.bot_spike", m.xy(best_s), "vs", m.xy(e), "band=%d" % (e in self.band()))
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

    def guard(self):
        return self.idx is not None and self.idx % 4 == 3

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
