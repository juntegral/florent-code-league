"""Enemy-side domain of the v16 builder (RaidMixin): the early raider and the sentinel siege of the enemy core.
Owned store use: claim job J_SIEGE, claim bit 26. Builders: number RAID_IDX is the raider (all game; RAID_IDX2
too from RAID_LATE; boards without a pit; and a reinforcement raider the core spawned on a builder's request, want_reinf /
core_reinf); number % 2 == 0 sieges in the SIEGE stance (core.py) while it has
siege work (siege_live). Both count as away for the defence (siege_member). Order in the chain: s_siege, s_raid.
docs/build-v16-2026-12-02.md 7, 8.

Rules used (docs/florent-docs.md): a spike hits every enemy on its 8 neighbours for 12 every 4 rounds and may not be
built on a tile touching an enemy core (Spike; R-SPK-02/03); builder build / heal are on orthogonal neighbours only,
heal 4 HP for 1 Ti (Builder Bot); harvester 30 HP, conveyor 20 HP (unit table); Voltium is the only ammo source
(Resources); a sentinel fires a 1-wide line along its facing, 5 straight / 4 diagonal (Sentinel)."""
from collections import deque

from fcode import EntityType, GameConstants  # noqa: F401

import hop
import ledger
import log  # noqa: F401
import nav  # noqa: F401
import tmpl
from const import *  # noqa: F401,F403

# the early raider (raid R1, 2026-12-02): opening builder RAID_IDX walks to the enemy side at once and spikes beside the
# enemy's harvesters / lines, stays RAID_HOLD rounds by each spike (longer while it is hurt) and walks on to the next.
RAID_IDX = 1          # the first builder (born r0): speed is the life of a raid (user 2026-12-02 21:xx, 22:xx)
# TF's line spikes (server r130c5 aland/dovre/lofoten A, 2026-12-04 agF/spikes.py, detail.py): 64 of 115 spikes went
# beside our lines (median 3 conveyors at birth), 30 of them after r400 and 112 of their 213 kills; they leave each
# spike at once (median 0 heals) and it lives a median 86 rounds; 5-7 of them alive at once late in aland / lofoten.
# Ours: 40 line spikes, 2 after r400 (the raid ended at r400), the raider held one spike at a time.
RAID_IDX2 = 5         # the late raider: odd (never a siege builder, raid.siege_role) and not 3 mod 4 (never the home guard,
#                       defense.guard): as builder 3 the guard became the raider at RAID_LATE and s_defend skipped most
#                       threats for it from then on (siege_member), so nobody guarded (health check 2026-12-04)
RAID_HOLD = 8         # rounds by a new spike: two strikes (12 + 12) kill a 20 HP conveyor; then on to the next spot
RAID_WALK = 40        # rounds a walk toward r6 / far goals may last before they are given up
RAID_LOOK = 100       # rounds before the raider looks again at an enemy harvester site
RAID_LIVE = 4         # raid spikes alive at most (+10% to every price each; TF late: 5-7 alive aland/lofoten A, 1 dovre)
RAID_KEEP = 80        # a raid spike stands at least this long (TF line spikes: median life 86)
RAID_FORGET = 150     # a raid spike not seen for this long no longer counts (TF line spikes: median life 86)
# guarding a contested raid spike (server v139/v140 vs Clankers, 14 games, scratchpad agK/raid/ana3.py, ana4.py): 84 of our
# 97 enemy-half spikes drew a counter-spike on a tile next to them (a median ~20 rounds after ours), healed ~9 times
# while it killed ours in 4 strikes (14 rounds); we healed our spikes 113 times in all (0 for most). Of the 204 pieces
# they rebuilt by our spikes, 128 came back at most 10 rounds after our spike died: the cut lasts as long as our spike.
# A spike hits 12 every 4 rounds (3 HP a round); a heal gives 4 HP for 1 Ti (docs Builder Bot), so the raider standing
# by its spike out of the counter's reach keeps it alive for <= 1 Ti a round, while our spike keeps hitting the counter
# and every enemy healer by it. Against TF 166 of 265 killed pieces were never rebuilt (no change needed there).
RAID_GUARD_TI = 2     # heals on one contested spike, in spike prices (beyond, a fresh cut elsewhere is cheaper)
RAID_BACK = 8         # walk (Manhattan) the raider goes back to guard a contested raid spike
RAID_PT = 4           # score points of one prey point (s_raid: RAID_PT x raid_prey; one walk step is 1 point)
RR_TIES = 4           # near-tied best spike spots scored by raid_reroute a round (CPU bound: one 0-1 BFS of my map
#                       each, cached RAID_HOLD rounds per tile)
# siege role (server v130/v133 top-5, 40 games with SIEGE, scratchpad agI/sent.py, first.py): 132 of 149 gaps between
# our successive siege sentinels were <= 60 rounds (next 86); the first one came a median 36, p90 90 rounds after entry
SIEGE_KEEP = 60       # rounds a builder keeps the role after its last siege sentinel
SIEGE_LOOK = 100      # rounds of siege work a builder gets per SIEGE period without a sentinel of its own
FIRE_NEED = 3         # the core's heal need from which siege work pauses (core_fire)
HIT_DMG = GameConstants.BUILDER_BOT_ATTACK_DAMAGE  # 2 a hit (raid_unbox)
HIT_COST = GameConstants.BUILDER_BOT_ATTACK_COST   # 2 Ti a hit
# reinforcement raiders (user 2026-12-04 17:2x, docs/RULINGS.md: "계산기 + 위기 감지", the empty side, a stuck raider's
# trigger keeps its job and the reinforcement carries the raid on). A builder asks with a TH_SENTRY word whose dir field
# is the reason (R_*); the core spawns one (core_reinf) and puts target and reason in its spawn word (comms.put_spawn).
R_LEAD, R_CUT, R_STUCK = 1, 2, 3
R_NAME = {R_LEAD: "lead", R_CUT: "cut", R_STUCK: "stuck"}
REINF_GAP = 6         # rounds between two reinforcement spawns: the request word lives 3 rounds (core reads threats(r, 3))
#                       and the new raider's claim shows 2 rounds after its birth (R-STORE-03), so it is counted by then
REINF_TREND = 40      # rounds back the lead is compared with (the slope of the ledger's tiebreak lead)
# H2 (experiments/2026-12-04-ideas batch1/batch2 H2, user ok 2026-12-04 20:4x): the enemy's Voltium harvesters are
# its sentinels' only ammo (docs Resources: 10 ammo a shot). All 8 core-kill losses of the v153 burst were sentinel
# kills after the enemy built Voltium harvesters we never broke, though our builders passed within 3 tiles (Merch
# hallands: (15,17) r192, (16,16) r205; four sentinels r384-392 fired exactly the 280 ammo those 140 Voltium gave).
VOLT_DETOUR = 6       # walk the raider adds to its current target to spike a Voltium harvester (batch1 H2 4)
VOLT_NEAR = 6         # reason c: the raider passes within this many tiles (Chebyshev) of it (batch1 H2 4 c)
VOLT_LATE = 150       # reason b: the 8 losses' Voltium harvesters stood r11-r206, the sentinels came 50-200 later
VOLT_LOW_HP = 2 * 12  # the raider stays off it at or below two spike strikes of HP (SPIKE_DAMAGE 12, builder 40)
VOLT_HOLD = 16        # the raider holds a spike beside a Voltium harvester up to this long while it stands: harvester 30 HP,
#                       a spike strike 12 every 4 rounds (docs Spike) = 3 strikes, 12 rounds after the first one
VOLT_BAR_WALK = 8     # rounds the raider tries to put the barrier on / before a broken Voltium harvester (RAID_HOLD)
# after it (user 2026-12-04 21:0x): each enemy Voltium harvester is spiked once; when it is gone and its tile empty a
# barrier (3 Ti base, 30 HP, docs Barrier) goes on the Voltium tile, or on the tile in front of it toward their core when
# the ore tile takes none, to get in the way of a rebuild. A rebuilt one is never gone back to.


class RaidMixin:
    def raider(self):
        """The raider while its raid is open: opening builder RAID_IDX on a board without a pit (walking only: a bot
        can never walk across a pit, docs "Islands")."""
        if getattr(self, "raid_off", None) is not None:
            return False                      # left the role: no raid spot it could reach for RAID_KEEP rounds (s_raid)
        if getattr(self, "reinf", None) is not None:
            return self.mem.pit is None       # a reinforcement raider (want_reinf / reinf_check): all its life
        if self.idx != RAID_IDX:
            # from RAID_LATE a second raider (TF: 4+ builders spiked our lines in aland A; our first raider died at
            # r260 / r34 / r152 in server aland / dovre / lofoten A and no one took its place)
            # it starts when our economy is laid out -- the stock pulses (core stance pulse_need: more than the keep, a
            # harvester and 60 over, nothing left to build) -- not at a round taken from one opponent (RAID_LATE 400:
            # TF placed 30 of its 64 line spikes after r400); a new map lays its economy out earlier or later
            if self.idx != RAID_IDX2 or not getattr(self, "pulse_need", False):
                return False
        return self.mem.pit is None

    def raid_prey(self, t):
        """Enemy pieces a spike on t would hit (its 8 tiles; R-SPK-03), weighted: Voltium harvester 6 (their only ammo
        source: v15 held 1,000-1,500 ammo from r140 in the dev losses), Ti harvester 3, conveyor / splitter 1."""
        m = self.mem
        n = 0
        for j in m.nb8(t):
            if m.bt[j] == T_ENEMY:
                k = m.bk[j]
                if k == K_HARV:
                    n += 6 if m.env[j] == E_VOLT else 3
                elif k in (K_CONV, K_SPLIT):
                    n += 1
        return n

    def raid_reroute(self, t, ec, r):
        """What a spike on t costs the enemy's lines beyond its prey (user 2026-12-04 19:1x, docs/RULINGS.md: put the
        spike where the enemy's line has to go the long, inefficient way round). Returns (stall, cut):
          cut   lines the spike's 8 tiles break: from each enemy belt in the reach that leaves it (a conveyor not facing
                another reach belt, or a splitter), walk back over the belts that feed it (ledger._upstream's rule) and
                take the enemy harvesters beside them outside the reach (those inside are prey, raid_prey). A walk that
                meets no harvester and whose belts touch a tile not in sight for ledger.STALE rounds is a line whose
                harvesters we have not seen: one each (ledger.values e_l);
          stall sum over those of the new conveyors the enemy must lay to link the line to its core again around the
                spike's reach: a 0-1 BFS on my map from the enemy core, its belts outside the reach cost 0, an empty or
                unknown tile 1, walls / void / other pieces and the reach blocked (a harvester: from its 4 tiles; an
                unseen line: from its belts upstream of the reach). A conveyor is at least one build (one round) during
                which that harvester's RATE (2.5 Ti a round) is lost, so stall x RATE is a lower bound on the Ti the cut
                takes; no way round: cut while the spike stands, RAID_KEEP rounds (the life we give a raid spike).
        Cached per tile RAID_HOLD rounds while no enemy piece is added to or dropped from my map (len(m.ebuild))."""
        cache = getattr(self, "rr_cache", None)
        if cache is None:
            cache = self.rr_cache = {}
        m = self.mem
        ver = len(m.ebuild)
        c = cache.get(t)
        if c is not None and r - c[0] < RAID_HOLD and c[1] == ver:
            return c[2]
        bk, bt, bdir, env, W = m.bk, m.bt, m.bdir, m.env, m.W
        ls = m.lg.seen                            # last round each tile was in sight (ledger.observe)
        reach = set(m.nb8(t))
        reach.add(t)

        def belt(v):
            return bt[v] == T_ENEMY and (bk[v] == K_SPLIT or (bk[v] == K_CONV and bdir[v]))
        harv = set()
        tails = []                                # belts upstream of the reach of each line with no harvester seen
        for j in reach:
            if not belt(j):
                continue
            if bk[j] == K_CONV:
                dx, dy = CD[bdir[j] - 1]
                x, y = j % W + dx, j // W + dy
                if m.inb(x, y) and m.idx(x, y) in reach and belt(m.idx(x, y)):
                    continue                      # feeds another belt of the reach: that one's walk covers it
            todo, seen, hs = [j], {j}, set()
            while todo and len(seen) <= 60:       # ledger._upstream's bound
                i = todo.pop()
                for v, d in m.nb4(i):
                    if v in seen or bt[v] != T_ENEMY:
                        continue
                    if bk[v] == K_HARV:
                        hs.add(v)
                    elif bk[v] == K_SPLIT or (bk[v] == K_CONV and bdir[v] and (bdir[v] - 1 + 2) % 4 == d):
                        seen.add(v)
                        todo.append(v)
            if hs:
                harv |= hs - reach
            else:
                # no harvester behind it: a line whose harvesters we have not seen only when its belts touch a tile
                # not in sight for ledger.STALE rounds (a tail in ground seen lately is a dead belt; local v75 dovre A:
                # 8 of 10 picks on tails counted without this cut nothing on the true board)
                up = seen - reach
                if up and any(ls[w] < 0 or r - ls[w] > ledger.STALE for v in up for w, _d in m.nb4(v)
                              if not belt(w) and bk[w] != K_HARV):
                    tails.append(up)
        stall = 0
        if harv or tails:
            foot = set(m.core_tiles(ec))
            dist = {}
            dq = deque()

            def cost(v):
                if v in reach or v in foot or env[v] == E_WALL or env[v] == E_VOID:
                    return None
                k = bk[v]
                if k in (K_CONV, K_SPLIT) and bt[v] == T_ENEMY:
                    return 0
                if k == K_NONE or k == K_MINE:
                    return 1
                return None
            for f in foot:
                for v, _d in m.nb4(f):
                    cv = cost(v)
                    if cv is not None and cv < dist.get(v, 1 << 30):
                        dist[v] = cv
                        if cv == 0:
                            dq.appendleft(v)
                        else:
                            dq.append(v)
            while dq:
                u = dq.popleft()
                du = dist[u]
                for v, _d in m.nb4(u):
                    cv = cost(v)
                    if cv is None:
                        continue
                    nd = du + cv
                    if nd < dist.get(v, 1 << 30):
                        dist[v] = nd
                        if cv == 0:
                            dq.appendleft(v)
                        else:
                            dq.append(v)
            for src in [[v for v, _d in m.nb4(h)] for h in harv] + tails:
                need = [dist[v] for v in src if v in dist]
                stall += min(min(need), RAID_KEEP) if need else RAID_KEEP
        res = (stall, len(harv) + len(tails))
        cache[t] = (r, ver, res)
        return res

    def raid_contested(self, t):
        """An enemy spike on one of t's 8 tiles: it hits our spike on t (R-SPK-03) - Clankers' answer to our raid
        spikes (84 of 97, server v139/v140)."""
        m = self.mem
        for j in m.nb8(t):
            if m.bt[j] == T_ENEMY and m.bk[j] == K_SPIKE:
                return True
        return False

    def volt_watch(self, r):
        """Watch the enemy's Voltium harvesters (my map) for H2: tile -> round last seen standing (vwatch); tiles we
        spiked one on (vdone: never again, user 2026-12-04 21:0x: going back to re-break a rebuilt one is a loss); a
        spiked one seen gone with its tile empty starts the barrier (vbar, volt_bar). Also notes once an enemy sentinel
        or gunner has been seen (vsg, reason a)."""
        m = self.mem
        vw = getattr(self, "vwatch", None)
        if vw is None:
            vw = self.vwatch = {}
            self.vdone = set()
            self.vbar = None
            self.vsg = None
        for i, (k, rr) in m.ebuild.items():
            if k == K_HARV and m.env[i] == E_VOLT and m.bt[i] == T_ENEMY:
                vw[i] = r
        for i in list(vw):
            if i in m.vis and not (m.bt[i] == T_ENEMY and m.bk[i] == K_HARV):
                del vw[i]
                self.mark(self._ct, "RAID.volt_gone", m.xy(i), "ours=%d" % (i in self.vdone))
                if i in self.vdone and m.bk[i] == K_NONE and self.vbar is None:
                    self.vbar = (i, r)
        if self.vsg is None:
            for _j, (k, _rr) in m.eturret.items():
                if k == K_SENT or k == K_GUN:
                    self.vsg = r
                    break

    def volt_bar(self, ct, r, here, ec):
        """H2 after the spike: a barrier on the broken Voltium harvester's tile, or (when the ore tile takes none:
        can_build_barrier) on the empty tile beside it nearest the enemy core (their builder comes from there to
        rebuild). Tried VOLT_BAR_WALK rounds; a tile taken again (rebuilt) is left alone."""
        m = self.mem
        h, r0 = self.vbar
        if r - r0 > VOLT_BAR_WALK or m.bk[h] != K_NONE:
            self.vbar = None
            return None
        front = [v for v, _d in m.nb4(h) if m.bk[v] == K_NONE and m.env[v] in (E_EMPTY, E_TI, E_VOLT)
                 and v not in m.ebot and v not in m.obot]
        front.sort(key=lambda v: m.core_d2(v, ec))
        tiles = [h] + front[:1]
        price = ct.get_barrier_cost()
        for t in tiles:
            if not self.adjacent(here, t) or not self.raid_bar_open(here, t):   # never box the raider (batch14 I4)
                continue
            if ct.get_global_resources() < price + self.reserve(ct, r):
                return (t, J_SIEGE)                   # wait a round for the 3 Ti
            p = m.pos(t)
            try:
                if ct.can_build_barrier(p):
                    ct.build_barrier(p)
                    self.mark(ct, "RAID.voltbar", m.xy(t), "harv=%d,%d" % m.xy(h), "on=%s" % ("ore" if t == h else "front"),
                              "cost=%d" % price)
                    self.vbar = None
                    return (t, J_SIEGE)
            except Exception:
                pass
        st = set()
        for t in tiles:
            st.update(self.stand_tiles(t))
        if st and self.go(ct, st):
            return (h, J_SIEGE)
        self.vbar = None
        return None

    def volt_pick(self, ct, r, here, best, bd, scored):
        """H2: the spike spot beside a standing enemy Voltium harvester the raider takes instead of its best spot when
        the walk to it adds at most VOLT_DETOUR to the walk to the best (walk to it + Manhattan from it to the best -
        walk to the best; walking is 4-way, nav.walk_dist_field). Only while one of (a) an enemy sentinel or gunner
        has been seen, (b) the round is past VOLT_LATE, (c) the raider is within VOLT_NEAR of that harvester holds, and
        none of: we spiked one on that tile before (vdone: once each), the raider is low on HP or boxed in (its walk
        reaches no tile 2 steps away), our core is under fire (core_fire). Returns (spot, stands, harvester, reason, d)
        or None."""
        m = self.mem
        vw = self.vwatch
        if not vw or self.core_fire():
            return None
        try:
            if ct.get_hp() <= VOLT_LOW_HP:
                return None
        except Exception:
            pass
        late = r > VOLT_LATE
        out = None
        lone = None
        for (sc, t, st, via, d) in scored:
            if via is not None:
                continue                          # a hop spot: the raider walks to Voltium, it does not jump there
            # cover (user 2026-12-04 21:0x; server v150 TF hallands: one spike at (16,16) r210 killed all three TF
            # Voltium harvesters at r219): the standing enemy Voltium harvesters and the Voltium tiles in the spike's
            # reach (its 8 tiles, R-SPK-03) - it breaks what stands and denies the empty tiles a rebuild would use
            hs = [j for j in m.nb8(t) if j in vw and j not in self.vdone and m.bt[j] == T_ENEMY and m.bk[j] == K_HARV
                  and m.env[j] == E_VOLT]
            if not hs:
                continue
            h = hs[0]
            why = "a" if self.vsg is not None else ("b" if late else ("c" if m.cheb(here, h) <= VOLT_NEAR else None))
            if why is None:
                continue
            if any(m.cheb(j, t) <= 2 for j in m.eturret):
                continue                          # their spike / turret by it: a fight, left to the raid as it was
            if best is not None and best != t and d + m.man(t, best) - bd > VOLT_DETOUR:
                continue
            nv = sum(1 for j in m.nb8(t) if m.env[j] == E_VOLT)
            cover = len(hs) + nv
            if nv <= 1:
                if lone is None:
                    lone = h                      # the spike would hit one harvester and deny no other tile
                continue
            if out is None or (-cover, d) < (-out[5], out[4]):
                out = (t, st, h, why, d, cover)
        if out is None and lone is not None and self.vbar is None:
            # no spot covers more than that one tile: barriers instead, on the empty Voltium tiles by it (volt_bar)
            e = None
            ec = m.enemy_core_guess()
            for j in m.order(m.ore):
                if ec is None or m.core_d2(j, ec) >= m.core_d2(j, m.core):
                    continue                      # their side only: our own Voltium tiles stay free for us
                if m.env[j] == E_VOLT and m.bk[j] == K_NONE and j not in self.vdone and m.cheb(j, lone) <= VOLT_NEAR \
                        and m.cheb(here, j) <= VOLT_NEAR and not any(m.cheb(q, j) <= 2 for q in m.eturret):
                    if e is None or m.man(here, j) < m.man(here, e):
                        e = j
            if e is not None:
                self.vdone.add(e)
                self.vbar = (e, r)
                self.mark(ct, "RAID.volt", m.xy(lone), "bar=%d,%d" % m.xy(e), "cover=1")
        return out

    def raid_spot_ok(self, t, ec):
        m = self.mem
        if m.env[t] == E_UNK or not m.buildable(t) or t in m.ebot or t in m.obot or t in self.danger:
            return False
        if m.core_cheb(t, ec) <= 1:
            return False                      # no spike touching the enemy core (R-SPK-02)
        for j in m.nb8(t):
            if m.bt[j] == T_OWN and m.bk[j] == K_SPIKE:
                return False                  # one spike per spot
        return True

    def s_raid(self, ct, r):
        """The raider: (1) hold by our raid spike and heal it while it has prey, (2) walk to the best spike spot by the
        enemy's harvesters and lines and build there, (3) with none known walk the ring around the enemy core."""
        if not self.raider():
            return False
        m = self.mem
        if m.core is None:
            return False
        here = self.me(ct)
        if hop.settle(ct, m, self.board, here, self.mark):
            return True                       # waiting beside our launcher for the throw
        ec = m.enemy_core_guess()
        if ec is not None:
            ub = self.raid_unbox(ct, r, here, ec)
            if ub:
                return ub
        if ec is None:
            return self.raid_probe(ct, r, here)
        if not getattr(self, "sym_done", False):
            self.sym_done = True
            self.mark(ct, "RAID.sym", ",".join(m.syms), "ec=%d,%d" % ec, "hops=%d" % getattr(self, "probe_hops", 0),
                      "idx=%s" % self.idx)
        trail = getattr(self, "etrail", None)
        if trail is None:
            trail = self.etrail = set()
        for i in m.ebot:
            if 2 <= m.core_cheb(i, ec) <= 3:
                trail.add(i)                  # R19: tiles enemy builders walked near their core
        keep = ct.get_spike_cost() + self.reserve(ct, r)
        if getattr(self, "ract", None) is None:
            self.ract = r                     # the clock of RAID.off starts with the enemy core known
        rj = getattr(self, "rj", None)
        rsp = getattr(self, "rsp", None)            # our raid spikes: tile -> [round built, round last seen standing]
        if rsp is None:
            rsp = self.rsp = {}
        guard = getattr(self, "rguard", None)       # Ti healed into each raid spike
        if guard is None:
            guard = self.rguard = {}
        gcap = RAID_GUARD_TI * ct.get_spike_cost()
        # H2: the barrier on / before a Voltium harvester our spike broke comes first (one move, 3 Ti)
        self.volt_watch(r)
        if self.vbar is not None:
            res = self.volt_bar(ct, r, here, ec)
            if res is not None:
                self.ract = r
                return res
        # 0 back to a contested raid spike near us (an enemy spike next to it): its life is the length of the cut
        if rj is None or rj["s"] != "hold":
            for v in rsp:
                if rsp[v][1] >= r - 2 and m.bt[v] == T_OWN and m.bk[v] == K_SPIKE and m.man(here, v) <= RAID_BACK \
                        and guard.get(v, 0) < gcap and self.raid_contested(v) and self.stand_tiles(v):
                    rj = self.rj = {"s": "hold", "t": v, "t0": r - RAID_HOLD}
                    self.mark(ct, "RAID.guard", m.xy(v), "healed=%d" % guard.get(v, 0))
                    break
        # 1 hold: stand by our spike and heal it while it still has prey or an enemy spike contests it
        if rj is not None and rj["s"] == "hold":
            self.ract = r
            t = rj["t"]
            gone = t in m.vis and not (m.bt[t] == T_OWN and m.bk[t] == K_SPIKE)
            contested = not gone and self.raid_contested(t)
            if gone:
                self.mark(ct, "RAID.lost", m.xy(t), "held=%d" % (r - rj["t0"]))
                rj = self.rj = None
            elif t in m.vis and self.raid_prey(t) == 0 and not contested:
                self.mark(ct, "RAID.clear", m.xy(t), "held=%d" % (r - rj["t0"]))
                rj = self.rj = None
            else:
                hurt = False
                if self.adjacent(here, t):
                    bid = m.bid.get(t)
                    p = m.pos(t)
                    try:
                        hurt = bid is not None and ct.get_hp(bid) < ct.get_max_hp(bid)
                        if hurt and guard.get(t, 0) < gcap and self.spare(ct, r) >= 1 and ct.can_heal(p):
                            ct.heal(p)
                            guard[t] = guard.get(t, 0) + 1
                            self.stats["raid_heal"] = self.stats.get("raid_heal", 0) + 1
                            return (t, J_SIEGE)
                    except Exception:
                        pass
                # leave a whole, uncontested spike after RAID_HOLD rounds (TF: build and walk on); stay while it is
                # being hurt or an enemy spike stands next to it, up to RAID_GUARD_TI spike prices of heals
                if guard.get(t, 0) >= gcap:
                    self.mark(ct, "RAID.guard_end", m.xy(t), "healed=%d" % guard[t])
                    rj = self.rj = None
                elif r - rj["t0"] >= RAID_HOLD and not hurt and not contested and not (
                        rj.get("vh") in self.vwatch and r - rj["t0"] < VOLT_HOLD):
                    self.mark(ct, "RAID.leave", m.xy(t), "prey=%d" % self.raid_prey(t))
                    rj = self.rj = None
                elif self.adjacent(here, t):
                    if not self.raid_deadbar(ct, r, here, ec, keep, {t}, False) and \
                            not self.raid_mine(ct, here, keep, {t}):
                        self.raid_bar(ct, here, ec, keep, {t})
                    return (t, J_SIEGE)
                else:
                    st = self.stand_tiles(t)
                    if st and self.go(ct, st):
                        return (t, J_SIEGE)
                    guard[t] = gcap                   # no walk to it: not guarded again (step 0)
                    rj = self.rj = None
        # 1b a reinforcement raider walks (hops when the Ti is there) to the side it was sent to first
        if getattr(self, "rtgt", None) is not None and self.reinf_walk(ct, r, here):
            self.ract = r
            return (here, J_SIEGE)
        # 1c a line our raid spike killed at the enemy core's ring: its barrier now (user 2026-12-04 21:0x, "1,3 콜라보")
        if self.raid_deadbar(ct, r, here, ec, keep, set(), True):
            self.ract = r
            return (here, J_SIEGE)
        # 2 the best spot by enemy harvesters / lines (my own map); none while RAID_LIVE raid spikes stand
        cost = ct.get_spike_cost()
        for t in list(rsp):
            if t in m.bid and m.bt[t] == T_OWN and m.bk[t] == K_SPIKE:
                rsp[t][1] = r
            elif t in m.vis or r - rsp[t][1] > RAID_FORGET:
                del rsp[t]
        # an old raid spike with no prey left only adds 10% to every price: take it down when we pass it. Not a young
        # one: the enemy puts its line back and the spike cuts it again for free (local n1 lofoten: taken down at 6
        # rounds, the raider paid for 9 new spikes on the same 4 tiles)
        for v, dd in m.nb4(here):
            if v in rsp and r - rsp[v][0] >= RAID_KEEP and m.bt[v] == T_OWN and m.bk[v] == K_SPIKE \
                    and self.raid_prey(v) == 0 and (rj is None or rj["t"] != v):
                p = m.pos(v)
                try:
                    if ct.can_destroy(p):
                        ct.destroy(p)
                        del rsp[v]
                        self.mark(ct, "RAID.down", m.xy(v))
                        return (v, J_SIEGE)
                except Exception:
                    pass
        best, bsc, bst = None, None, None
        second, ssc = None, None
        scored = []
        cands = set()
        for i, (k, rr) in m.ebuild.items():
            if k in (K_HARV, K_CONV, K_SPLIT) and m.bt[i] == T_ENEMY:
                cands.update(m.nb8(i))
        ban = getattr(self, "raid_ban", None)
        if ban is None:
            ban = self.raid_ban = {}
        if len(rsp) >= RAID_LIVE:
            cands = set()
            self.ract = r                     # its spikes stand: the raid is on
        # the walk to each spot is the walked distance (one field a turn from the raider), and a spot no walk reaches is
        # dropped unless a launcher hop from a walked tile lands on one of its stands (raid_hop). By Manhattan the
        # raiders picked spots no walk reached all game (health check 2026-12-04, gotland A: raiders 1 and 3 had 595
        # RAID.pick, 438 RAID.far, 0 RAID.spike in 1000 rounds; nav.walk to the stands None with and without danger)
        wd, hopf = None, None
        bvia = None
        sd = {}                                   # walk (or hop) distance to each scored spot (volt_pick)
        for t in m.order(cands):
            if ban.get(t, -1) > r or not self.raid_spot_ok(t, ec):
                continue
            n = self.raid_prey(t)
            if n < 3:
                continue
            st = self.stand_tiles(t)
            if not st:
                continue
            if wd is None:
                wd = nav.walk_dist_field(m, here, m.N, None if here in self.danger else self.danger)
            ds = [wd[v] for v in st if v in wd]
            via = None
            if ds:
                d = min(ds)
            else:
                if hopf is None:
                    hopf = self.raid_hop_from(ct, r, wd) or ()
                h = self.raid_hop(st, hopf)
                if h is None:
                    continue
                d, via = h
            # farther from the enemy core = fewer of their healers and turrets near (dev b101: two healers out-healed a
            # spike by their core at r30-37); TF's line spikes sat a median 12 (Chebyshev) from our core, up to 23:
            # far lines, long walks for their menders. An enemy builder within 2 heals the prey or hits the spike.
            eb = sum(1 for i in m.ebot if m.cheb(i, t) <= 2)
            sc = RAID_PT * n - d + min(m.core_cheb(t, ec), 12) - RAID_PT * eb + \
                (3 if (rj is not None and rj["t"] == t) else 0)
            scored.append((sc, t, st, via))
            sd[t] = d
            if bsc is None or sc > bsc:
                second, ssc = best, bsc
                best, bsc, bst, bvia = t, sc, st, via
            elif ssc is None or sc > ssc:
                second, ssc = t, sc
        # two (or more) spots within one prey point of the best (RAID_PT: the gap is walk / distance only, not what the
        # spike hits): the one that costs the enemy's lines more (raid_reroute: more harvester-rounds of re-laying
        # around the spike, then more harvesters cut); the best score otherwise. User 2026-12-04 19:1x ("기존 로직에
        # 있어서 두가지 선택지가 존재한다면"). Local v75 aland / fano A (c0b2142): 1 exact tie in 15 picks; the second
        # best was 0-3 points behind in 4 of 12, 4-9 in the rest.
        rr_note = None
        tied = [x for x in scored if bsc is not None and x[0] > bsc - RAID_PT]
        if len(tied) > 1:
            tied.sort(key=lambda x: -x[0])
            d0 = best
            k0 = self.raid_reroute(d0, ec, r)
            kb = k0
            for (_s, t, st, via) in tied[:RR_TIES]:
                if t == d0:
                    continue
                k = self.raid_reroute(t, ec, r)
                if k > kb:
                    kb = k
                    best, bst, bvia = t, st, via
            if best != d0:
                second = d0
                rr_note = (d0, k0, kb)
        # H2: a spot beside an enemy Voltium harvester within VOLT_DETOUR of the way (volt_pick); not while boxed in
        vnote = None
        if scored and wd is not None and max(wd.values()) >= 2:
            vp = self.volt_pick(ct, r, here, best, sd.get(best, 0),
                                [(x[0], x[1], x[2], x[3], sd[x[1]]) for x in scored])
            if vp is not None:
                d_best = best
                if vp[0] != best:
                    second = best
                    best, bst, bvia = vp[0], vp[1], None
                    bsc = next(x[0] for x in scored if x[1] == best)
                    rr_note = None
                vnote = vp + (int(vp[0] != d_best),)
                if rj is not None and rj["t"] == best:
                    rj["vh"] = vp[2]
        resv = {t for t in (best, second) if t is not None}   # spike tiles kept free of mines / barriers (R11: -9)
        if best is not None:
            if rj is None or rj["t"] != best:
                rj = self.rj = {"s": "go", "t": best, "t0": r}
                if vnote is not None:
                    rj["vh"] = vnote[2]
                self.mark(ct, "RAID.pick", m.xy(best), "prey=%d" % self.raid_prey(best), "score=%d" % bsc)
                if vnote is not None:
                    self.mark(ct, "RAID.volt", m.xy(vnote[2]), "spot=%d,%d" % m.xy(best), "why=%s" % vnote[3],
                              "d=%d" % vnote[4], "cover=%d" % vnote[5], "moved=%d" % vnote[6])
                if rr_note is not None:
                    d0, k0, kb = rr_note
                    self.mark(ct, "RAID.reroute", m.xy(best), "stall=%d" % kb[0], "cut=%d" % kb[1], "over",
                              m.xy(d0), "stall=%d" % k0[0], "cut=%d" % k0[1], "ties=%d" % len(tied))
            if here in bst:
                p = m.pos(best)
                if ct.get_global_resources() >= cost + self.reserve(ct, r):
                    if ct.can_build_spike(p):
                        ct.build_spike(p)
                        self.mark(ct, "RAID.spike", m.xy(best), "prey=%d" % self.raid_prey(best), "cost=%d" % cost)
                        log.dot(ct, p, (255, 255, 0))
                        rj["s"] = "hold"
                        rj["t0"] = r
                        rsp[best] = [r, r]
                        if rj.get("vh") is not None:
                            for j in m.nb8(best):         # H2: spiked once; never gone back to
                                if m.env[j] == E_VOLT and m.bt[j] == T_ENEMY and m.bk[j] == K_HARV:
                                    self.vdone.add(j)
                    else:
                        ban[best] = r + 30        # refused (a hidden mine or a bot on it)
                        self.rj = None
                self.ract = r
                return (best, J_SIEGE)
            if self.raid_mine(ct, here, keep, resv):
                return (best, J_SIEGE)
            if bvia is None:
                # a walk reaches the stands: still hop when a launcher gets there sooner at a price the round pays for
                # (hop.route: rounds saved x hop_lam > the launcher's price). Before this the raider walked whenever a
                # walk existed: local v16 vs v75 E40, symmetry settled at r1 on fano A (RAID.sym hops=0), the raider
                # walked (5,5) -> (8,14) and spiked at r24; 0 hops in fano A/B, 0-2 RAID.hopto in the 16x16-24x18 maps
                # (user 2026-12-04 19:4x "작은맵에서 점프를 잘 안함"). A round sooner at the spot is worth the enemy
                # income it starts cutting, so the round is priced at the larger of ours and the enemy estimate (as
                # reinf_pays); the spike's price and the reserve stay in the stock.
                spare = ct.get_global_resources() - cost - self.reserve(ct, r)
                lam = max(1.0, ledger.our_income(m), ledger.enemy_income_est(m))
                if not m.eturret:
                    # no enemy spike / sentinel / gunner seen yet: the first raid spike lands before their answer
                    # exists, which the income price does not see (user 2026-12-04 20:0x "점프 가치가 초반에 엄청나").
                    # Every round saved then pays the launcher: the round is priced at the launcher itself.
                    lam = max(lam, float(ct.get_launcher_cost()))
                if self.go(ct, bst, hop_ti=max(0, spare), hop_lam=lam):
                    self.ract = r
                    return (best, J_SIEGE)
            elif here == bvia:
                # at the launch tile: the hop (hop.route builds the launcher beside us toward the stands); the spike's
                # price and the reserve stay in the stock
                spare = ct.get_global_resources() - cost - self.reserve(ct, r)
                if self.go(ct, bst, hop_ti=max(0, spare), hop_lam=max(1.0, ledger.our_income(m))):
                    self.mark(ct, "RAID.hopto", m.xy(best), "via=%d,%d" % m.xy(bvia))
                    self.ract = r
                    return (best, J_SIEGE)
            elif self.go(ct, {bvia}):
                self.ract = r
                return (best, J_SIEGE)
            ban[best] = r + 10
            self.rj = None
        if r - self.ract > RAID_KEEP:
            # no raid spike, no step toward a spot and no spot it could reach for RAID_KEEP rounds (the life of one line
            # spike's cut): this builder leaves the raider role for the economy at home (gotland A above: two raiders,
            # 0 spikes all game; local b05_rot_24x24 A: the late raider boxed in at (8,9) re-picked a spot every 10)
            self.raid_off = r
            self.rj = None
            self.mark(ct, "RAID.off", "idle=%d" % (r - self.ract), "spikes=%d" % self.stats.get("RAID.spike", 0))
            return False
        # 3 no spot known. R6 (user 2026-12-02 21:0x): with the symmetry confirmed (one candidate), the images of the ore
        # by our core are the enemy's first harvester sites - look there first. Else the ring around the enemy core.
        if self.raid_deadbar(ct, r, here, ec, keep, resv, False) or self.raid_mine(ct, here, keep, resv):
            return (here, J_SIEGE)
        goals = set()
        if len(m.syms) == 1:
            for o in m.ore:
                if m.core_cheb(o, m.core) <= 6:
                    j = m.image(o, m.syms[0])
                    if m.env[j] == E_UNK:
                        goals.add(j)
            if self.raid_walk(ct, r, goals, "RAID.r6"):
                return (here, J_SIEGE)
            # then the images of all our ore not looked at for RAID_LOOK rounds: the enemy's far harvesters, whose long
            # lines TF cut (spikes up to 23 from our core) and whose menders have the longest walk
            look = getattr(self, "rlook", None)
            if look is None:
                look = self.rlook = {}
            for j in m.vis:
                if j in look:
                    look[j] = r
            goals = set()
            for o in m.ore:
                j = m.image(o, m.syms[0])
                if m.core_cheb(j, ec) >= m.core_cheb(j, m.core):
                    continue                  # our half: the image of the enemy's ore
                if j not in look:
                    look[j] = -RAID_LOOK
                if r - look[j] >= RAID_LOOK:
                    if m.walkable(j) and j not in self.danger:
                        goals.add(j)
                    else:
                        goals.update(self.stand_tiles(j))
            if self.raid_walk(ct, r, goals, "RAID.far"):
                return (here, J_SIEGE)
            goals = set()
        for dx in range(-5, 7):
            for dy in range(-5, 7):
                x, y = ec[0] + dx, ec[1] + dy
                if not m.inb(x, y):
                    continue
                t = m.idx(x, y)
                if 3 <= m.core_cheb(t, ec) <= 4 and m.walkable(t) and t not in self.danger and t not in m.vis:
                    goals.add(t)
        if not goals:
            for dx in range(-5, 7):
                for dy in range(-5, 7):
                    x, y = ec[0] + dx, ec[1] + dy
                    if m.inb(x, y):
                        t = m.idx(x, y)
                        if 3 <= m.core_cheb(t, ec) <= 5 and m.walkable(t) and t not in self.danger and t != here:
                            goals.add(t)
        if goals and self.go(ct, goals):
            return (here, J_SIEGE)
        if self.raid_bar(ct, here, ec, keep, resv):
            return (here, J_SIEGE)
        return False

    # ================================================================ boxed in on the enemy half
    def raid_unbox(self, ct, r, here, ec):
        """The raider on the enemy half with all 4 sides closed (a builder steps only N/E/S/W and builds a launcher
        only on an orthogonal side, docs "Move" / "Build": no side open = no walk and no launcher tile). User
        2026-12-04 20:1x (docs/RULINGS.md): break a blocking mine and walk or hop out. Server d148-d152, 105 games
        (experiments/2026-12-04-unbox/boxed_server.txt): raider boxes of 3+ rounds were closed by our own raid spike /
        barrier (6: TF aland A (26,28) 33 rounds by 2 own barriers + own spike, then died), an enemy mine (jazz tjorn
        A (15,9): 3 walls + 1 mine, 59 rounds to the game's end), enemy barriers (TF aland A (16,28): 29 rounds, died)
        and enemy builders (opened by themselves). Cheapest first:
          1 our own barrier / raid spike: destroy it (free, no action cooldown, docs "Destroy") and step out through
            it the same round when the engine allows; lowest price first, a spike with the fewest prey last; never
            the spike being held (rj hold), never a launcher (a hop's);
          2 a known enemy mine (mem.emine): hit it (MINE_HP 5 / 2 a hit = 3 hits, 6 Ti); probe_mines clears it;
          3 the launcher hop needs an open side: the next walk (go with hop_ti) builds one when it pays;
          5 a builder on a side: wait, it moves on its own (before 4: no Ti spent on a box that opens by itself);
          4 an enemy building: hit it when its hits cost less Ti than a new builder (the raider is lost otherwise)
            and end before an enemy spike by us kills us (12 every 4 rounds);
          else nothing opens a side: ask for a reinforcement (want_reinf R_STUCK, rbox_dead); walled in by terrain
            alone (never opens): self-destruct after that ask.
        Not while holding by our raid spike (it has no walk to make then)."""
        m = self.mem
        if m.core is None or m.core_cheb(here, ec) >= m.core_cheb(here, m.core):
            return False
        rj = getattr(self, "rj", None)
        if rj is not None and rj["s"] == "hold" and self.adjacent(here, rj["t"]):
            return False
        sides = m.nb4(here)
        occ = m.obot | set(m.ebot)
        if any(m.walkable(v) and v not in occ for v, d in sides):
            self.rbox = None
            return False
        box = getattr(self, "rbox", None)
        if box is None or box["q"] != here:
            box = self.rbox = {"q": here, "r0": r, "said": set(), "hit": {}}
            self.mark(ct, "RAID.boxed", m.xy(here), "sides=" + "/".join(
                ("bot" if (m.walkable(v) and v in occ) else
                 ("%s%d" % ("o" if m.bt[v] == T_OWN else "e", m.bk[v]) if m.bk[v] != K_NONE else "w"))
                for v, d in sides))
        said = box["said"]

        def once(tag, *a):
            if tag not in said:
                said.add(tag)
                self.mark(ct, tag, *a)
        held = rj["t"] if (rj is not None and rj["s"] == "hold") else None
        # a builder on a side moves on its own; our launcher on a side throws (a hop: ours or a builder's beside us)
        bots_side = any((m.walkable(v) and v in occ) or (m.bt[v] == T_OWN and m.bk[v] == K_LAU) for v, d in sides)
        # 1 our own piece the raider builds out here: a barrier first (lowest price); a raid spike (its cut is lost)
        # only when no builder on a side will open one by itself, the fewest prey first. Not a launcher: it is another
        # builder's hop (hop.route; local b226 B vs v75 r113-r174: the raider destroyed builder 929517474's hop
        # launcher on its only side 7 times, the hop gave up each time) or our own (hop.settle waits for its throw)
        price = {K_BAR: ct.get_barrier_cost(), K_SPIKE: ct.get_spike_cost()}
        d_of = {v: d for v, d in sides}
        own = [v for v, d in sides if m.bt[v] == T_OWN and m.bk[v] in price and v != held
               and not (bots_side and m.bk[v] == K_SPIKE)]
        own.sort(key=lambda v: (price[m.bk[v]], self.raid_prey(v) if m.bk[v] == K_SPIKE else 0))
        for v in own:
            p = m.pos(v)
            try:
                if ct.can_destroy(p):
                    k = m.bk[v]
                    ct.destroy(p)
                    if v in getattr(self, "rsp", {}):
                        del self.rsp[v]
                    self.mark(ct, "RAID.unbox_destroy", m.xy(v), "k=%d" % k, "box=%d" % (r - box["r0"]))
                    # out through it this round (destroy takes no action cooldown): beside the enemy core the freed
                    # tile took an enemy spike the next round (local b208 A vs v75: barrier (5,13) destroyed r20,
                    # enemy spike there r21, the raider dead r34)
                    try:
                        if ct.can_move(CARD[d_of[v]]):
                            ct.move(CARD[d_of[v]])
                            self.mark(ct, "RAID.unbox_out", m.xy(v))
                    except Exception:
                        pass
                    return (v, J_SIEGE)
            except Exception:
                pass
        if not ct.can_act():
            return (here, J_SIEGE)
        ti = ct.get_global_resources()
        # 2 a known enemy mine
        for v, d in sides:
            if v in m.emine and v not in occ:
                p = m.pos(v)
                if ti < HIT_COST:
                    once("RAID.unbox_ti", m.xy(v), "ti=%d" % ti)
                    return (here, J_SIEGE)        # the hit waits for the Ti; not hopeless
                if ct.can_fire(p):
                    ct.fire(p)
                    box["hit"][v] = box["hit"].get(v, 0) + 1
                    self.mark(ct, "RAID.unbox_mine", m.xy(v), "hit=%d" % box["hit"][v], "box=%d" % (r - box["r0"]))
                    return (v, J_SIEGE)
        # 5 first: a builder on a side moves on its own (server d148-d152: 377 of 408 enemy-half boxes of our builders
        # had a builder on a side; boxes of 3+ rounds were 32 in all, so most opened within 2 rounds without a hit)
        if bots_side:
            once("RAID.unbox_wait", m.xy(here))
            return (here, J_SIEGE)
        # 4 an enemy building whose hits cost less than a builder and end in our life under an enemy spike
        life = None
        if m.spike_danger(here):
            try:
                hp = ct.get_hp(ct.get_id())
            except Exception:
                hp = GameConstants.BUILDER_BOT_MAX_HP
            life = -(-hp // GameConstants.SPIKE_DAMAGE) * GameConstants.SPIKE_FIRE_COOLDOWN
        best, bh = None, None
        for v, d in sides:
            if m.bt[v] != T_ENEMY or m.bk[v] in (K_NONE, K_CORE, K_MINE) or v in occ:
                continue
            bid = m.bid.get(v)
            try:
                hp = ct.get_hp(bid) if bid is not None else None
            except Exception:
                hp = None
            if hp is None:
                continue
            hits = -(-hp // HIT_DMG)
            if hits * HIT_COST > ct.get_builder_bot_cost() or (life is not None and hits >= life):
                continue
            if bh is None or hits < bh:
                best, bh = v, hits
        if best is not None:
            p = m.pos(best)
            if ti >= HIT_COST + self.reserve(ct, r) and ct.can_fire(p):
                ct.fire(p)
                self.mark(ct, "RAID.unbox_bar", m.xy(best), "k=%d" % m.bk[best], "left=%d" % (bh - 1),
                          "box=%d" % (r - box["r0"]))
                return (best, J_SIEGE)
            once("RAID.unbox_ti", m.xy(best), "ti=%d" % ti)
            return (here, J_SIEGE)                # the hit waits for the Ti; not hopeless
        # nothing here opens a side
        self.rbox_dead = r
        once("RAID.unbox_stuck", m.xy(here), "life=%s" % life)
        if all(m.env[v] in (E_WALL, E_VOID) for v, d in sides) and r - box["r0"] >= 2:
            # walls / pit / the board's edge on all 4 sides never open (local b226 A vs v75: an enemy launcher threw
            # the raider into the walled tile (8,0) at r161; it stood there 404 rounds to the game's end). A builder
            # adds 20% to every price while it lives (docs "Cost scaling"); after two rounds (want_reinf asks on odd
            # rounds) it frees that and its unit-cap place (docs "Self-destruct")
            self.mark(ct, "RAID.unbox_sd", m.xy(here), "box=%d" % (r - box["r0"]))
            ct.self_destruct()
        return (here, J_SIEGE)

    # ================================================================ reinforcement raiders
    def reinf_check(self, ct, r):
        """Our first rounds: the core's spawn word says we were spawned as a reinforcement raider, with its target."""
        if getattr(self, "reinf", None) is not None or r - self.born > 2 or self.sentry is not None:
            return
        b = self.board
        n, rr = b.spawn()
        got = b.spawn_reinf()
        m = self.mem
        if got is None or ((self.born - rr) & 1023) > 1 or not m.inb(got[0][0], got[0][1]):
            return
        (x, y), rc = got
        self.reinf = rc
        self.rtgt = m.idx(x, y)
        self.rtgt0 = r
        self.job = None
        self.djob = None
        self.mark(ct, "RAID.reinf", "why=%s" % R_NAME.get(rc, rc), "to=%d,%d" % (x, y))

    def reinf_walk(self, ct, r, here):
        """Walk (launcher hops with Ti beyond a spike and the reserve, a round priced at our income) to within 2 of
        the target; done there, or after 2 x RAID_WALK rounds (a far side on a 32-wide map is ~40 steps)."""
        m = self.mem
        t = self.rtgt
        if m.cheb(here, t) <= 2 or r - self.rtgt0 > 2 * RAID_WALK:
            self.mark(ct, "RAID.reinf_at" if m.cheb(here, t) <= 2 else "RAID.reinf_gone", m.xy(t),
                      "rounds=%d" % (r - self.rtgt0))
            self.rtgt = None
            return False
        W = m.W
        tx, ty = t % W, t // W
        goals = set()
        for dx in range(-2, 3):
            for dy in range(-2, 3):
                if m.inb(tx + dx, ty + dy):
                    v = m.idx(tx + dx, ty + dy)
                    if m.walkable(v) and v not in self.danger and v not in m.obot:
                        goals.add(v)
        hop_ti = 0
        try:
            spare = ct.get_global_resources() - ct.get_spike_cost() - self.reserve(ct, r)
            if spare >= ct.get_launcher_cost():
                hop_ti = spare
        except Exception:
            hop_ti = 0
        return self.go(ct, goals, hop_ti=hop_ti, hop_lam=max(1.0, ledger.our_income(m)))

    def raid_out(self, r, ec):
        """Our raiders out now: fresh claims of job J_SIEGE on the enemy half (the raiders claim J_SIEGE all game;
        siege builders in SIEGE count too, which only asks for fewer), plus this builder when it raids."""
        m = self.mem
        n = 1 if self.raider() else 0
        tiles = []
        for (x, y, j) in self.board.claims(r, 2, self.slot):
            if j == J_SIEGE and m.inb(x, y):
                i = m.idx(x, y)
                if m.core_d2(i, ec) < m.core_d2(i, m.core):
                    n += 1
                    tiles.append(i)
        return n, tiles

    def reinf_pays(self, ct, r, n_out):
        """The calculator (user: "계산기"): one more raider pays when the enemy income it can still cut over its horizon
        beats its price. All in Ti, from this unit's ledger (ledger.values):
          pool     = the enemy harvest income still flowing (linked enemy harvesters x 2.5 x yield; cut ones excluded);
          c        = what one raider keeps cut: our cut on them over the raiders out (theirs_cut / n_out), at least
                     one Ti harvester's 2.5 a round (a raid spike needs prey >= 3, one Ti harvester: raid_prey);
          marginal = min(c, pool - n_out x c): what is left after the raiders out take theirs;
          damage   = marginal x T, T = min(rounds left, RAID_KEEP) (a line spike's cut lasts a median 86 rounds);
          price    = builder cost + its spikes (marginal / 2.5 spike prices, at least one) + its +20% scale tax on
                     everything we build over T: our income x T x 0.2 / (scale + 0.2) (as ledger.sentry_pays;
                     docs/florent-docs.md 1334).
        Returns (pays, damage, price)."""
        m = self.mem
        left = max(0, 1000 - r)
        if left <= 0:
            return False, 0, 0
        v = ledger.values(m, r)
        pool = v[1]
        c = max(ledger.RATE, v[2] / max(1, n_out))
        marginal = min(c, max(0.0, pool - n_out * c))
        if marginal <= 0:
            return False, 0, 0
        T = min(left, RAID_KEEP)
        scale = ct.get_scale_percent() / 100.0
        # the tax base is what we spend a round: our income. A raider's own ledger has seen few of our harvesters (it
        # left at birth), so there the larger of our income and the enemy's estimate stands in (asks less, not more)
        inc = ledger.our_income(m)
        if self.raider():
            inc = max(inc, ledger.enemy_income_est(m))
        price = ct.get_builder_bot_cost() + ct.get_spike_cost() * max(1.0, marginal / ledger.RATE) \
            + inc * T * 0.2 / (scale + 0.2)
        damage = marginal * T
        return damage > price, int(damage), int(price)

    def reinf_target(self, r, ec, crowd):
        """WHERE (user: "예상못할만한 반대편", the side the enemy builders left empty): the known enemy line piece on
        their half (else the image of our ore there, once the symmetry is settled) farthest across the core-to-core
        axis from the mean of crowd (enemy builders in sight and our raiders out); prey weight, then the distance from
        the enemy core (far lines: long walks for their menders), break ties. None when nothing is known."""
        m = self.mem
        W = m.W
        cx, cy = m.core[0] + 0.5, m.core[1] + 0.5
        ax, ay = ec[0] + 0.5 - cx, ec[1] + 0.5 - cy

        def lat(i):
            return (i % W - cx) * (-ay) + (i // W - cy) * ax

        mu = sum(lat(i) for i in crowd) / len(crowd) if crowd else None
        cands = {}
        for i, (k, rr) in m.ebuild.items():
            if k in (K_HARV, K_CONV, K_SPLIT) and m.bt[i] == T_ENEMY and m.core_d2(i, ec) < m.core_d2(i, m.core):
                cands[i] = 6 if (k == K_HARV and m.env[i] == E_VOLT) else (3 if k == K_HARV else 1)
        if not cands and len(m.syms) == 1:
            for o in m.ore:
                j = m.image(o, m.syms[0])
                if m.core_d2(j, ec) < m.core_d2(j, m.core):
                    cands[j] = 3
        if not cands:
            return None
        norm = max(1.0, (ax * ax + ay * ay) ** 0.5)
        best, bk = None, None
        for i in m.order(cands):
            # lateral distance in whole tiles from the crowd's mean (3-tile bands: a builder's reach of a few steps)
            key = (int(abs(lat(i) - mu) / norm) // 3 if mu is not None else 0, cands[i], min(m.core_cheb(i, ec), 12))
            if bk is None or key > bk:
                best, bk = i, key
        return best

    def want_reinf(self, ct, r):
        """WHEN (user: "우리팀이 좀 불리해질것 같을때", a raider that waits on its trigger): on odd rounds a builder asks the
        core for a reinforcement raider when one of these holds and reinf_pays says yes:
          stuck - this raider has held / guarded one spike past RAID_HOLD (hurt or contested): its job stays there;
          lead  - a home builder while no raider of ours is out: its ledger lead projected to r1000 at the slope of
                  the last REINF_TREND rounds is below 0 (nobody watches their half; its enemy side is the mirror prior);
          cut   - a home builder: they keep more of our income cut than it knows we keep of theirs (cut_lead < 0).
        Each unit's ledger knows the half it has seen: a raider's has few of our harvesters (its lead read -235 at r51
        on TF puppet lofoten A, its "lead" fired at once), a home builder's few of our cuts on them; so the raider asks
        only when stuck and the home builders on lead / cut.
        One request word at a time (the TH_SENTRY threat slot with dir = reason)."""
        m = self.mem
        hist = getattr(self, "lhist", None)
        if hist is None:
            hist = self.lhist = []
        if r % 10 == 0:
            hist.append((r, ledger.lead(m)))
            del hist[:-(REINF_TREND // 10 + 1)]
        if r % 2 == 0 or r < 20 or self.sentry is not None or m.core is None or m.pit is not None:
            return
        if self.home or self.heal_need:
            return                            # the core spawns none then (core.spawn): no word to hold a threat slot
        ec = m.enemy_core_guess()
        if ec is None:
            return
        for (kind, x, y, a, d) in self.board.threats(r, 2):
            if kind == TH_SENTRY and d:
                return                        # a request stands
        raid = self.raider()
        why = 0
        rj = getattr(self, "rj", None)
        if raid and rj is not None and rj["s"] == "hold" and r - rj["t0"] > RAID_HOLD:
            why = R_STUCK
        if raid and r - getattr(self, "rbox_dead", -99) <= 2:
            why = R_STUCK                     # boxed in with no side to open (raid_unbox step 5): its raid is over
        n_out, tiles = self.raid_out(r, ec)
        if not why and not raid and n_out == 0 and hist and r - hist[0][0] >= REINF_TREND:
            r0, l0 = hist[0]
            ld = ledger.lead(m)
            slope = (ld - l0) / float(r - r0)
            if slope < 0 and ld + slope * (1000 - r) < 0:
                why = R_LEAD
        if not why and not raid and ledger.cut_lead(m) < 0:
            why = R_CUT
        if not why:
            return
        if ct.get_global_resources() < ct.get_builder_bot_cost() + ct.get_spike_cost():
            return
        n_eff = n_out - 1 if why == R_STUCK else n_out   # the stuck raider cuts nothing new
        ok, dmg, price = self.reinf_pays(ct, r, max(0, n_eff))
        if not ok:
            if r - getattr(self, "rwant_r", -99) >= 50:
                self.rwant_r = r
                self.mark(ct, "RAID.want_no", "why=%s" % R_NAME[why], "out=%d" % n_out, "dmg=%d" % dmg,
                          "price=%d" % price)
            return
        crowd = list(m.ebot) + tiles + ([self.me(ct)] if raid else [])
        t = self.reinf_target(r, ec, crowd)
        if t is None:
            t = m.idx(ec[0], ec[1])           # nothing known of their lines: toward their core (s_raid looks there)
        x, y = m.xy(t)
        self.board.put_threat(ct, r, TH_SENTRY, x, y, why)
        self.mark(ct, "RAID.want", "why=%s" % R_NAME[why], "to=%d,%d" % (x, y), "out=%d" % n_out, "dmg=%d" % dmg,
                  "price=%d" % price, "lead=%d" % ledger.lead(m))

    def raid_hop_from(self, ct, r, wd):
        """The state of the hop search this turn: (walked field wd, {launcher tile: (walk rounds to the tile beside it,
        that tile) or None}, tiles a throw may not land on), or None without Ti for a launcher beyond the spike's price
        and the reserve. Launcher tiles are looked at only where a stand needs them (raid_hop)."""
        m = self.mem
        try:
            if ct.get_global_resources() < ct.get_launcher_cost() + ct.get_spike_cost() + self.reserve(ct, r):
                return None
        except Exception:
            return None
        nav.prep(m)                           # hop.land_ok reads mem._nf (the pit tiles)
        return (wd, {}, self.danger | hop.enemy_launcher_reach(m))

    def raid_hop(self, st, hopf):
        """(rounds, launch tile) of the quickest walk + hop onto a stand in st (a hop is 2 rounds: build, thrown; a
        throw lands within r^2 26 of the launcher, docs/florent-docs.md 1100), or None."""
        if not hopf:
            return None
        wd, lc, bad = hopf
        m = self.mem
        W, H = m.W, m.H
        best = None
        for s in st:
            if not hop.land_ok(m, s, bad):
                continue
            sx, sy = s % W, s // W
            for dx, dy in hop.DISK:
                x, y = sx + dx, sy + dy
                if not (0 <= x < W and 0 <= y < H):
                    continue
                L = y * W + x
                if L in lc:
                    f = lc[L]
                else:
                    f = None
                    if hop.launch_ok(m, L, L):
                        for u, d in m.nb4(L):
                            du = wd.get(u)
                            if du is not None and (f is None or du < f[0]):
                                f = (du, u)
                    lc[L] = f
                if f is not None and (best is None or f[0] + 2 < best[0]) and hop.pit_ok(m, L, s):
                    best = (f[0] + 2, f[1])
        return best

    def raid_walk(self, ct, r, goals, tag):
        """A step toward goals; goals walked toward for RAID_WALK rounds without being reached are given up (local
        n2 dovre: the late raider stepped between (18,17) and (18,18) toward an r6 goal from r433 to the game end)."""
        gone = getattr(self, "rgone", None)
        if gone is None:
            gone = self.rgone = set()
        goals = goals - gone
        if not goals:
            return False
        key, t0, last = getattr(self, "rgo", (None, r, r))
        if key != tag or r - last > 2:
            t0 = r                            # a new walk (another goal kind, or other work in between)
        elif r - t0 > RAID_WALK:
            gone |= goals
            self.rgo = (None, r, r)
            self.mark(ct, tag + ".gone", len(goals))
            return False
        self.rgo = (tag, t0, r)
        if self.go(ct, goals):
            self.mark(ct, tag, len(goals))
            return True
        return False

    def raid_probe(self, ct, r, here):
        """Symmetry not settled (symm.py): hop toward tiles whose sight drops a candidate (user 2026-12-02 21:0x: the
        raider jumps until the symmetry is confirmed; experiments/2026-12-03-v16/symhop.py, official maps: median 5 /
        max 17 rounds against 11 / 44 walking). Landing: a seen tile within the throw that sees the most probe tiles;
        with none, the one nearest a probe tile if nearer than here. Without Ti or a launcher spot: walk to a tile that
        sees one."""
        m = self.mem
        probe = m.sym_probe()
        if not probe:
            return False
        nav.prep(m)                          # hop.land_ok reads mem._nf (the pit tiles)
        W = m.W
        vis = tmpl.VISION[20]
        try:
            price = ct.get_launcher_cost()
            rich = ct.get_global_resources() >= price + ct.get_spike_cost() + self.reserve(ct, r)
        except Exception:
            rich = False
        if rich:
            hx, hy = here % W, here // W
            best = None
            seen = {}
            for L, d in m.nb4(here):
                if not hop.launch_ok(m, L, here):
                    continue
                for T in hop.landings(m, L, self.danger):
                    if T in seen or T == here or m.env[T] == E_UNK or not m.walkable(T) or not hop.pit_ok(m, L, T):
                        continue
                    n = 0
                    for q in tmpl.tiles(W, m.H, T, vis):
                        if q in probe:
                            n += 1
                    seen[T] = L
                    if best is None or n > best[0]:
                        best = (n, T, L)
            if best is not None and best[0] == 0:
                # no landing sees a probe tile: the landing nearest one, if nearer than here
                pl = list(probe)
                cur = min((hx - p % W) ** 2 + (hy - p // W) ** 2 for p in pl)
                bd = None
                for T, L in seen.items():
                    tx, ty = T % W, T // W
                    dd = min((tx - p % W) ** 2 + (ty - p // W) ** 2 for p in pl)
                    if bd is None or dd < bd[0]:
                        bd = (dd, T, L)
                best = (0, bd[1], bd[2]) if bd is not None and bd[0] < cur else None
            if best is not None:
                n, T, L = best
                p = m.pos(L)
                if ct.can_build_launcher(p):
                    ct.build_launcher(p)
                    hop.put_request(ct, self.board, T, W)
                    m._hop = (L, T, r)
                    self.probe_hops = getattr(self, "probe_hops", 0) + 1
                    self.mark(ct, "RAID.hop", m.xy(L), "land=%d,%d" % m.xy(T), "sees=%d" % n, "cands=%d" % len(m.syms),
                              "price=%d" % price)
                    return True
        sees = set()
        for p in probe:
            sees.update(tmpl.tiles(W, m.H, p, vis))
        if self.go(ct, sees):
            self.mark(ct, "RAID.probe", len(m.syms))
            return True
        return False

    def raid_mine(self, ct, here, keep, resv):
        """R19 (C order 4th, user 2026-12-02 21:0x): a mine on a tile next to us that enemy builders walked, 2-3 tiles
        from their core; never on a reserved spike tile; only with the spike price and the reserve left (R3: -5)."""
        m = self.mem
        trail = getattr(self, "etrail", None)
        # before r150 only: our enemy-side mines from r150 in the 70 server v130/v133 games vs the top 5 were 356
        # mines, 7,583 Ti, 5 enemy builders killed (r<150: 205, 2,884 Ti, 5 kills;
        # experiments/2026-12-04-v16-prune/minecat.out)
        if not trail or self.pulse_need or ct.get_current_round() >= 150:
            return False
        try:
            if ct.get_global_resources() < ct.get_mine_cost() + keep:
                return False
        except Exception:
            return False
        for v, d in m.nb4(here):
            if v in trail and v not in resv and m.env[v] == E_EMPTY and m.bk[v] == K_NONE and v not in m.ebot \
                    and v not in m.obot:
                p = m.pos(v)
                if ct.can_build_mine(p):
                    ct.build_mine(p)
                    trail.discard(v)
                    self.mark(ct, "RAID.mine", m.xy(v))
                    return True
        return False

    def raid_bar_open(self, here, v):
        """raid_unbox's test after a barrier on v: one side of here still walkable and free of builders."""
        m = self.mem
        occ = m.obot | set(m.ebot)
        return any(u != v and m.walkable(u) and u not in occ for u, d in m.nb4(here))

    def raid_bar_price(self, ct, r):
        """A barrier's price: its cost plus its +1% scale tax on what we still spend (wallsite._wl_price)."""
        return self._wl_price(ct, self.mem, r)

    def raid_deadbar(self, ct, r, here, ec, keep, resv, walk):
        """Dead-line barrier (user 2026-12-04 21:0x, docs/RULINGS.md "분탕 벽 1·2·3"): an enemy conveyor / splitter our
        raid spike killed (ledger ecut, a "c" cut still seen empty within ledger.REBUILD rounds, on a tile beside one of
        our raid spikes) gets a barrier on its empty tile, so the enemy clears BARRIER_MAX_HP (30) with 2-damage hits
        (15 hits, 30 Ti, one a round) before it can relay there. Merch did this to us (server v153 lofoten: 6 barriers
        on our core inlets r752-789, our income 0 from r760). Our spike beside it hits every enemy builder that comes
        to hit it (12 every 4 rounds, docs Spike).
        Value: the enemy harvesters upstream of the dead piece (ledger._upstream, as ledger.line_values) x RATE x the
        15 rounds of clearing; price: raid_bar_price. Placed only when value > price, with the spike price and the
        reserve kept (keep), never on a reserved spike tile and never where the raider would be boxed (raid_bar_open).
        The dead piece on or next to the enemy core's ring (core_cheb <= 2, every line of theirs ends there) first and
        walked to at once (walk); others only from where the raider stands."""
        m = self.mem
        rsp = getattr(self, "rsp", None)
        cut = m.lg.ecut
        if not rsp or not cut:
            return False
        bc = ct.get_barrier_cost()
        if ct.get_global_resources() < bc + keep:
            return False
        clear = -(-GameConstants.BARRIER_MAX_HP // HIT_DMG)
        price = None
        cands = []
        for i, c in cut.items():
            if c[0] != "c" or r - c[2] > ledger.REBUILD or m.bk[i] != K_NONE or not m.buildable(i):
                continue
            ring = m.core_cheb(i, ec) <= 2
            # only a tile we can build on now, or a ring tile we would walk to: the upstream walk (up to 60 tiles,
            # ledger._upstream) is run for those alone (10 ms a turn)
            if not (self.adjacent(here, i) or (walk and ring and m.man(here, i) <= RAID_BACK)):
                continue
            if i in resv or i in m.ebot or i in m.obot or not any(j in rsp for j in m.nb8(i)):
                continue
            up = len(ledger._upstream(m, i, T_ENEMY, lambda j: True))
            val = ledger.RATE * max(1, up) * clear
            if price is None:
                price = self.raid_bar_price(ct, r)
            if val <= price:
                continue
            cands.append((0 if ring else 1, -val, m.core_cheb(i, ec), i, val, up))
        if not cands:
            return False
        cands.sort()
        for (rk, _nv, _cd, i, val, up) in cands:
            if not self.adjacent(here, i):
                continue
            if not self.raid_bar_open(here, i):
                continue
            p = m.pos(i)
            if ct.can_build_barrier(p):
                ct.build_barrier(p)
                self.mark(ct, "RAID.deadbar", m.xy(i), "value=%d" % val, "price=%d" % price, "up=%d" % up,
                          "ring=%d" % (1 - rk))
                return True
        if walk:
            for (rk, _nv, _cd, i, val, up) in cands:
                if rk != 0 or m.man(here, i) > RAID_BACK:
                    continue
                st = self.stand_tiles(i)
                if st and self.go(ct, st):
                    return True
        return False

    def raid_bar(self, ct, here, ec, keep, resv):
        """R18 (C order last, user 2026-12-02 21:0x): only beside the enemy core, a barrier on an empty tile touching it."""
        m = self.mem
        if m.core_cheb(here, ec) > 2:
            return False
        try:
            if ct.get_global_resources() < ct.get_barrier_cost() + keep:
                return False
        except Exception:
            return False
        cut = m.lg.ecut
        opts = []
        for v, d in m.nb4(here):
            if m.core_cheb(v, ec) == 1 and v not in resv and m.env[v] == E_EMPTY and m.bk[v] == K_NONE \
                    and v not in m.ebot and v not in m.obot and self.raid_bar_open(here, v):
                # inlet (user 2026-12-04 21:0x "분탕 벽 3"): a ring tile their line enters through - an enemy belt
                # beside it outside the ring, or a dead piece of theirs on it (ledger ecut) - before a plain ring tile
                up = 0
                inlet = v in cut
                for u, dd in m.nb4(v):
                    if m.core_cheb(u, ec) == 2 and m.bt[u] == T_ENEMY and m.bk[u] in (K_CONV, K_SPLIT):
                        inlet = True
                        up = max(up, len(ledger._upstream(m, u, T_ENEMY, lambda j: True)))
                opts.append((0 if inlet else 1, -up, v, up))
        opts.sort()
        for (rk, _nu, v, up) in opts:
            p = m.pos(v)
            if ct.can_build_barrier(p):
                ct.build_barrier(p)
                if rk == 0:
                    self.mark(ct, "RAID.inletbar", m.xy(v), "up=%d" % up,
                              "price=%d" % self.raid_bar_price(ct, ct.get_current_round()))
                else:
                    self.mark(ct, "RAID.bar", m.xy(v))
                return True
        return False

    def siege_role(self):
        """An even builder sieges only while it has siege work (siege_live), else it works as an odd one (econ, home
        defence, core heals). Server v130/v133 top-5: with the role for every even builder for the rest of the game, 7
        losses had SIEGE on and 0 siege sentinels; even builders acted in 2.2% of their rounds against 7.9% for odd
        ones (Fable aland A, 9 of them died, lost on tiebreak by 140 Ti; scratchpad agC/siege3.py)."""
        if self.phase != SIEGE or self.idx is None or self.idx % 2 != 0 or self.raider() or self.core_fire():
            return False
        ct = self._ct
        r = ct.get_current_round()
        c = getattr(self, "_srole", None)
        if c is None or c[0] != r:
            c = (r, self.siege_live(ct, r))
            self._srole = c
        return c[1]

    def siege_live(self, ct, r):
        """Siege work: (1) a sentinel of ours placed in the last SIEGE_KEEP rounds (heal it), (2) a hurt own siege
        sentinel beside us, (3) a buildable siege tile known (siege_pick), (4) look once per SIEGE period: walk over
        while this builder has not been by the enemy core. At most SIEGE_LOOK rounds of (2)-(4) per period without a
        sentinel of its own. Apart from these, two guards by our siege sentinels (siege_guard)."""
        m = self.mem
        ec = m.enemy_core_guess()
        if ec is None:
            return False
        last = getattr(self, "siege_last", -1000)
        if r - last <= SIEGE_KEEP or self.siege_guard(r, ec):
            return True
        # SIEGE_LOOK rounds of siege work in this period with no sentinel of ours: done for the period (local dovre
        # TOPR seed 1: 2-4 builders walked between targets by the enemy core r125-r425 and built none)
        sw = getattr(self, "swork", None)
        if sw is not None and sw[0] == self.since and r - max(sw[1], last) > SIEGE_LOOK:
            return False
        live = self.siege_work(ct, r, ec)
        if live and (sw is None or sw[0] != self.since):
            self.swork = (self.since, r)
        return live

    def siege_guard(self, r, ec):
        """Two builders stand by our siege sentinels while one lives (step 3 stays by them, step 1 heals them), outside
        the work budget. TF puppet dovre B (us B): two builders stood by our sentinel (3,8) r500-r700 and it shot the
        core dead at r709; with none there the enemy put a sentinel on (3,13) that killed it at r636 (core 500 at
        r1000)."""
        m = self.mem
        mine = [t for t in self.siege_tiles(ec) if m.bk[t] == K_SENT and m.bt[t] == T_OWN]
        if not mine:
            return False
        n = 0
        for (x, y, j) in self.board.claims(r, 2, self.slot):
            if j == J_SIEGE and m.inb(x, y) and any(m.cheb(m.idx(x, y), t) <= 2 for t in mine):
                n += 1
        return n < 2

    def siege_work(self, ct, r, ec):
        m = self.mem
        here = self.me(ct)
        tiles = self.siege_tiles(ec)
        for t in tiles:
            if m.bk[t] == K_SENT and m.bt[t] == T_OWN and m.cheb(here, t) <= 2:
                bid = m.bid.get(t)
                try:
                    if bid is not None and ct.get_hp(bid) < ct.get_max_hp(bid):
                        return True
                except Exception:
                    pass
        if self.siege_pick(ct, here, tiles, r) is not None:
            return True
        if m.core_cheb(here, ec) <= 5:
            self.siege_seen = self.since     # looked in this SIEGE period
        # look: not yet by the enemy core in this period (a builder spawned late looks too: TF puppet dovre A, the
        # siege sentinels that killed the core at r467 came from builders born r230-r420, 277 rounds into SIEGE)
        return getattr(self, "siege_seen", -1) != self.since

    def siege_pick(self, ct, here, tiles, r):
        """The siege sentinel tile to build next and its stand tiles, or None: fewer than 6 of ours on the lines, ammo
        for 3 shots in hand (with ammo >= 30 at build 2 of 140 siege sentinels fired no shot, with < 30 27 of 41;
        scratchpad agI/sent.py), a known, buildable, safe, not banned non-ore tile with a free stand tile. The tiles
        (siege_tiles) need no tightening: all 181 server v130/v133 top-5 siege sentinels stood on a core line in reach
        and 4,610 of their 4,642 shots hit the core; TF dovre A's 13 sentinels / 32 shots was ammo, not placement."""
        m = self.mem
        if not hasattr(self, "siege_ban"):
            self.siege_ban = {}
        mine = sum(1 for t in tiles if m.bk[t] == K_SENT and m.bt[t] == T_OWN)
        if mine >= 6 or ct.get_global_ammo() < 30:
            return None
        cands = []
        for t in m.order(tiles):
            fd, n = tiles[t]
            if m.env[t] == E_UNK or not m.buildable(t) or t in m.ebot or t in m.obot or t in self.danger:
                continue
            if m.env[t] in (E_TI, E_VOLT) or self.siege_ban.get(t) == self.since:
                continue
            # never on our own core's ring (its 8 inlets, one stack a round each): local b081_mx_25x25 A, siege
            # sentinels on (10,8) and (10,7) beside our core (8,7) sealed two inlets (health check 2026-12-04)
            if m.core is not None and m.core_cheb(t, m.core) <= 1:
                continue
            stands = self.stand_tiles(t)
            if not stands:
                continue
            dist = min(m.man(here, v) for v in stands)
            cands.append((dist - 4 * n, len(cands), t, stands))
        # best first; a tile that cuts our walks or lies on our line (builder.cuts) is passed over
        for sc, k, t, stands in sorted(cands):
            if not self.cuts(t):
                return (t, stands)
        return None

    def siege_member(self):
        """Builders on enemy-side duty (the defence reads this: they answer only threats on our core): the siege
        builders and the raider. The siege builders drop out while our core is under fire (siege_role, core_fire)."""
        return self.siege_role() or self.raider()

    def core_fire(self):
        """Our core is under fire (the core's heal need, core.py, at FIRE_NEED or more: hit at 4+ a round, or a sentinel
        on a core line that has hit it). Siege work stops (no Ti on siege sentinels or their heals) and the siege
        builders count as home builders for the core heals and the defence (s_healcore, s_defend). Server v136 TF
        tjorn A: TF sentinels shot our core from r150; our siege builder at (19,8) built and healed two siege
        sentinels by the enemy core (r155 Ti 83 -> 24, r176 73 -> 13), 0 core heals, the core died at r190. TF puppet
        samso A (seeds 1, 2): two siege builders paused at r195, 39 core heals r190-245 against 17, the core's low 168
        against 36. The raider keeps its raid: pulled home too, it lost the r47 raid there and one of two games."""
        f = self.heal_need >= FIRE_NEED
        if f != getattr(self, "_fire", False):
            self._fire = f
            if self.raider() or (self.phase == SIEGE and self.idx is not None and self.idx % 2 == 0):
                self.mark(self._ct, "SIEGE.fire" if f else "SIEGE.fire_end", "need=%d" % self.heal_need,
                          "ti=%d" % self._ct.get_global_resources())
        return f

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
        that beat our defence in every dev game; docs/build-v16-2026-12-02.md 4.3). Claim bit 26 (self.sflag): in SIEGE
        this builder does siege work (the core's leave clock starts at the first one); outside it, a builder near the
        enemy core holds a buildable siege tile (the core's re-entry)."""
        if not self.siege_role():
            m = self.mem
            ec = m.enemy_core_guess()
            if self.phase == EXPAND and ec is not None and m.core_cheb(self.me(ct), ec) <= 7 \
                    and self.siege_pick(ct, self.me(ct), self.siege_tiles(ec), r):
                self.sflag = r
            return False
        m = self.mem
        here = self.me(ct)
        ec = m.enemy_core_guess()
        ectiles = set(m.core_tiles(ec))
        # 1 heal a hurt own sentinel / spike next to us (by the enemy core only). The heals (1 Ti each) and the siege
        # sentinel (2) leave the defence share in the stock like every other spend here (reserve: with an enemy spike on
        # our line and no spike of ours beside it, that spike's price). Local v16 (54cc153) vs Clankers puppet
        # cl135_dovre_B (instrumented act_spike): enemy spikes on our line waited 50-70 rounds at a time with no
        # titanium for the side spike (the stock rising 12 -> 68 in 70 rounds, under 1 a round against the passive
        # 2.5) while siege builders healed by the enemy core 589 times; in the 21 cl135-cl139 games, 604 siege heals
        # and 10 siege sentinels fell in the rounds a home enemy spike stood unanswered
        keep = self.reserve(ct, r)
        for v, d in m.nb4(here):
            if ct.get_global_resources() < 1 + keep:
                break
            if m.bt[v] == T_OWN and m.bk[v] in (K_SENT, K_SPIKE) and m.core_cheb(v, ec) <= 7:
                bid = m.bid.get(v)
                try:
                    if bid is not None and ct.get_hp(bid) < ct.get_max_hp(bid) and ct.can_heal(m.pos(v)):
                        ct.heal(m.pos(v))
                        self.mark(ct, "SIEGE.heal", m.xy(v))
                        self.sflag = r
                        return (v, J_SIEGE)
                except Exception:
                    pass
        # 2 a sentinel on a core line (siege_pick: ammo >= 30, as the counter-sentinel, defense.py; server v130/v133
        # top-5 70 games: 37 of our 191 sentinels were built with ammo < 10 in 9 games, TF dovre A 0 shots from 5)
        tiles = self.siege_tiles(ec)
        mine = [t for t in tiles if m.bk[t] == K_SENT and m.bt[t] == T_OWN]
        pick = self.siege_pick(ct, here, tiles, r)
        if pick is not None:
            best, bst = pick
            fd = tiles[best][0]
            if here in bst:
                p = m.pos(best)
                if m.bk[best] == K_MINE and m.bt[best] == T_OWN and ct.can_destroy(p):
                    ct.destroy(p)
                if ct.get_global_resources() >= ct.get_sentinel_cost() + keep and ct.can_build_sentinel(p, fd):
                    ct.build_sentinel(p, fd)
                    self.siege_last = r
                    self.mark(ct, "SIEGE.sentinel", m.xy(best), fd.value)
                    log.dot(ct, p, (0, 255, 255))
                self.sflag = r
                return (best, J_SIEGE)
            if self.go(ct, bst):
                self.sflag = r
                self.sfail = 0
                return (best, J_SIEGE)
            # no walk to it 4 turns running (one blocked step is often a unit in the way): the tile is dropped for this
            # SIEGE period, so siege_live does not keep the role on a tile we cannot reach (local aland v75: a 100-round
            # ban drew two builders from home toward the enemy core for 8 rounds every 100)
            self.sfail = getattr(self, "sfail", 0) + 1
            if self.sfail >= 4:
                self.siege_ban[best] = self.since
                self.sfail = 0
                self.mark(ct, "SIEGE.ban", m.xy(best))
        # 3 stay by our sentinels (to heal them) or walk toward the enemy core (looking, siege_live 4)
        if mine:
            stands = set()
            for t in mine:
                stands |= self.stand_tiles(t)
            if here in stands:
                return (here, J_SIEGE)
            if self.go(ct, stands):
                # claimed on the sentinel, so the walk counts toward its two guards (siege_guard)
                return (min(mine, key=lambda t: m.man(here, t)), J_SIEGE)
        if getattr(self, "siege_seen", -1) == self.since:
            return False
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
            self.lfail = 0
            self.sflag = r                   # siege work under way: holds the core's SIEGE leave clock (core.py)
            return (here, J_SIEGE)
        # at the core lines, or no walk there 4 turns running (one blocked step is often a unit in the way): done
        # looking (the old step 3 kept pulling such builders back to the lines after econ stepped them off; they
        # shuttled there with nothing to do, server v130/v133 agC losses.md 2)
        self.lfail = getattr(self, "lfail", 0) + 1
        if here in goals or self.lfail >= 4:
            self.siege_seen = self.since
            self.lfail = 0
        return False


def core_reinf(board, r, alive, last, out=None, base=None):
    """The core's pick for a reinforcement raider: the freshest request word (TH_SENTRY with dir = reason, last 3
    rounds) once REINF_GAP rounds have passed since the last one, while fewer than sentry.SENTRY_MAX builders live.
    At most one reinforcement in flight: out = our raiders out now (fresh J_SIEGE claims on the enemy half, as
    RaidMixin.raid_out), base = the same count when the last reinforcement was spawned; while out is above base the
    last one still raids, so none more. Server v147 Fable B dovre: spawns r48, r54, r60 (REINF_GAP apart), 7 builders
    at r100 and Ti collected flat at 420 r100-r200 (experiments/2026-12-04-v147diag/results.txt 3).
    Returns ((x, y), reason) or None."""
    import sentry
    if alive >= sentry.SENTRY_MAX or r - last < REINF_GAP:
        return None
    if out is not None and base is not None and out > base:
        return None
    best = None
    for (kind, x, y, a, d) in board.threats(r, 3):
        if kind == TH_SENTRY and d and (best is None or a < best[0]):
            best = (a, (x, y), d)
    return None if best is None else (best[1], best[2])
