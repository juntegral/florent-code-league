"""Core turn: sense, team stance (hysteresis), spawn, ammo (docs/build-v16-2026-12-02.md 3, 4.1).

The stance is the one predicate every builder reads (alex 'cooked' form, docs/reference-alex-structure.md 0.3): a phase
(OPEN / EXPAND / SIEGE / RACE) plus a home-threat flag (DEFEND). Entry and exit thresholds differ."""
from fcode import GameConstants, Position

import econ
import log
import raid
import sentry
from comms import Board
from const import (DEFEND, EXPAND, K_BAR, K_GUN, K_SENT, K_SPIKE, OPEN, RACE, SIEGE, STANCE_NAME, TH_BOT, TH_HARV, TH_LINE,
                   J_SIEGE, N_CLAIM, T_ENEMY, T_OWN, TH_SENTRY, TH_SPIKE, TH_TURRET, TH_WALL, TURRETS)
from mem import Mem

HOME_D2 = 100          # a threat this close to the core (squared) is a home threat
SIEGE_AMMO = 120
SIEGE_R = 50
QUICK = 20             # a spawn dead within this many rounds died young (track_spawns)
HOLD = 80              # rounds no replacement is spawned after two young deaths in a row (spawn)
# SIEGE is left after this many rounds with no ammo spent and no siege work, or 2x with no ammo spent; RACE is then
# reachable. Server v130/v133 top-5, games with siege sentinels: 14 of 1,934 gaps between our ammo spends after entry
# were >= 100 rounds (p99 69), and 28 of 32 first siege sentinels came within 90 rounds of entry; the 7 losses with
# SIEGE and no siege sentinel went 473-869 rounds with ammo in hand and no sentinel shot (scratchpad agI/shotgap.py,
# first.py, sent.py). Re-entry: 2x this many rounds after
# leaving on a report of a buildable siege tile (claim bit 26, raid.py s_siege; local dovre TOPR seed 1 re-entered the
# round after leaving on a tile the builders could not use), else 3x as a new look: 3 of 32 server first siege sentinels
# came 111-568 rounds after entry, and TF puppet dovre A's core kill (r467, sentinels from r429) became a tiebreak when
# the siege never came back. A look costs the even builders at most SIEGE_LOOK rounds each (raid.py siege_live).
SIEGE_IDLE = 100
PASSIVE_TITANIUM_AMOUNT = GameConstants.PASSIVE_TITANIUM_AMOUNT
PASSIVE_TITANIUM_INTERVAL = GameConstants.PASSIVE_TITANIUM_INTERVAL
# no delivery for 10 harvester outputs (one stack every 4 rounds, docs/florent-docs.md 1219): no harvester of ours
# feeds the core (a linked one would show in one of the 10 four-round windows unless spending hid every one)
STARVE = 40


class Core:
    def __init__(self, ct):
        self.mem = Mem(ct)
        self.board = Board()
        p = ct.get_position()
        self.mem.core = (p.x, p.y)
        self.phase = OPEN
        self.since = 0
        self.home = 0
        self.last_threat = -100
        self.spike_open = False
        self.spawned = 0
        self.spawn_rounds = []
        self.watch = {}       # unit id of a builder spawned in the last QUICK rounds -> (spawn round, last seen d2,
        #                       99 while unhurt)
        self.fate = []        # per resolved spawn, oldest first: death round if it died within QUICK rounds, else 0
        self.area = self.mem.W * self.mem.H
        self.ti_hist = []        # titanium in hand, the last 5 rounds (a delivery test, turn)
        self.last_in = 0         # last round a titanium delivery showed
        self.first_threat = None
        self.hp_hist = []
        self.last_hit = -100
        self.heal = 0
        self.pulse = 0
        self.island = False
        self.ammo_after = 0      # ammo after last turn's conversion (a drop since = our turrets fired)
        self.last_spend = -1000
        self.left = -1000        # round SIEGE was last left
        self.posts = {}          # sentry post (x, y) -> round its sentry was spawned (sentry.core_post)
        self.last_flag = -1000   # last round a builder reported siege work (claim bit 26)
        self.last_reinf = -1000  # round the last reinforcement raider was spawned (raid.core_reinf)
        try:
            self.island = ct.get_pit() is not None and not ct.pit_crossable()
        except Exception:
            self.island = False

    def b0(self):
        """Opening builders: the opening titanium goes into builders first (user ruling 2026-12-02 F1 #2), but each one
        adds 20% to every later price. Server v124 vs the top five on 28-36 wide maps: our 5 builders left 6-72 Ti at
        r10 and 3-4 harvesters at r20 on varanger; their 3-4 left 169-295 Ti and 7-8 harvesters (TF varanger r50 18
        harvesters to our 12, experiments/2026-12-04-v16)."""
        a = self.area
        if a < 560:
            return 3
        return 4

    def turn(self, ct):
        r = ct.get_current_round()
        b = self.board
        b.read(ct)
        m = self.mem
        m.sense(ct, r)
        ti = ct.get_global_resources()
        # ---- home threats: what the core sees plus fresh reports near the core
        threat = 0
        for i in m.ebot:
            if m.core_d2(i, m.core) <= HOME_D2:
                threat += 1
                x, y = m.xy(i)
                b.put_threat(ct, r, TH_BOT, x, y)
        for i, (k, rr) in m.eturret.items():
            if rr == r and m.core_d2(i, m.core) <= HOME_D2:
                threat += 2
                x, y = m.xy(i)
                b.put_threat(ct, r, TH_SPIKE if k == K_SPIKE else TH_TURRET, x, y)
        for i, (k, rr) in m.ebuild.items():
            if rr == r and k == K_BAR and m.core_cheb(i, m.core) <= 1:
                threat += 1
                x, y = m.xy(i)
                b.put_threat(ct, r, TH_WALL, x, y)
        for (kind, x, y, a, d) in b.threats(r, 3):
            i = m.idx(x, y)
            if kind in (TH_LINE, TH_HARV, TH_SENTRY):
                continue
            if m.core_d2(i, m.core) <= HOME_D2:
                threat += 1
        if threat:
            self.last_threat = r
            if self.first_threat is None:
                self.first_threat = r
        # ---- an enemy spike at home with none of our spikes beside it (seen now, or reported in the last 3 rounds)
        spk = [i for i, (k, rr) in m.eturret.items() if k == K_SPIKE and r - rr <= 3 and m.core_d2(i, m.core) <= HOME_D2]
        spk += [m.idx(x, y) for (kind, x, y, a, d) in b.threats(r, 3) if kind == TH_SPIKE
                and m.core_d2(m.idx(x, y), m.core) <= HOME_D2]
        # and a sentinel / gunner on a core line with none of our spikes beside it (server v133 TF samso B r92/r94: two
        # builders spawned while sentinel (22,14) shot the core, the stock 190 -> 39, its spike waited to r112)
        spk += [i for i, (k, rr) in m.eturret.items() if k in (K_SENT, K_GUN) and r - rr <= 3 and self.hits_core(i, k)]
        so = any(not any(m.bk[j] == K_SPIKE and m.bt[j] == T_OWN for j in m.nb8(i)) for i in spk)
        if so != self.spike_open:
            log.dl(ct, "SPAWN.hold" if so else "SPAWN.free", "spikes=%d" % len(set(spk)), "ti=%d" % ti)
            self.spike_open = so
        # ---- stance
        old = (self.phase, self.home)
        home = self.home
        if threat:
            home = 1
        elif r - self.last_threat > 20:
            home = 0
        phase = self.phase
        if phase == OPEN and (r >= 30 or threat):
            phase = EXPAND
        ammo = ct.get_global_ammo()
        if ammo < self.ammo_after or ammo < SIEGE_AMMO:
            self.last_spend = r  # the idle clock runs only with SIEGE_AMMO in hand: short of it the siege waits on
            # Voltium, not on a tile (TF puppet dovre B: our siege sentinel's shots waited on ammo 0-10 from r500)
        if phase == EXPAND and r >= SIEGE_R and ammo >= SIEGE_AMMO and not self.island and r < 940 \
                and (self.left < 0 or r - self.left >= 3 * SIEGE_IDLE
                     or (r - self.left >= 2 * SIEGE_IDLE and b.siege_flags(r) > 0)):
            phase = SIEGE        # our own sentinels on the enemy core's lines once ammo is in hand
        elif phase == SIEGE:
            # siege work (claim bit 26) holds the clock, up to 2x: local tjorn CUTT, the siege builders learned the
            # enemy core at r125 (SIEGE from r50) and walked over, first sentinel r155, SIEGE left r153 without it
            if b.siege_flags(r) > 0:
                self.last_flag = r
            idle = r - max(self.since, self.last_spend)
            if idle >= 2 * SIEGE_IDLE or (idle >= SIEGE_IDLE and r - self.last_flag >= SIEGE_IDLE):
                phase = EXPAND
                self.left = r
        if phase == EXPAND and r >= 940:
            phase = RACE
        if phase != self.phase:
            self.since = r
        self.phase, self.home = phase, home
        if (phase, home) != old:
            log.dl(ct, "STANCE", STANCE_NAME[phase] + ("+DEFEND" if home else ""), "threat=%d" % threat, "ti=%d" % ti)
        # ---- core under fire: how many builders should heal it (4 HP per heal for 1 Ti, R-HEAL-01)
        hp = ct.get_hp()
        self.hp_hist.append(hp)
        self.hp_hist = self.hp_hist[-7:]
        drop = max(0, self.hp_hist[0] - hp)
        rate = drop / float(len(self.hp_hist) - 1 or 1)
        self.rate = rate
        heal = 0
        if drop > 0:
            heal = min(7, int(rate / 4.0) + 2)
            self.last_hit = r
        elif hp < 500 and r - self.last_hit < 12:
            heal = 2
        elif hp < 500:
            # heal-back (need 1, a value no hit gives): the HP a past attack took is a shorter fuse for the next one
            # (500 HP; a sentinel takes 18 every 2 rounds, a heal gives 4 for 1 Ti: docs/florent-docs.md 1028/1092/
            # 1366), so one builder near home tops the core up while nothing shoots it, at most 125 Ti for 500 HP.
            # Without it the need fell to 0 twelve rounds after the last hit: server v139/v140 TF lofoten A, the core
            # kept 74 HP from r200 to r428 (0 heals; 6 builders, 1+ within 8 tiles in 203 of 228 rounds; 5-85 Ti), then two new
            # sentinels (7,2)/(6,5) took it in 5 shots (r429-r434); v138 TF tjorn B kept 286 from r150 to r206 and
            # died at r238 to sentinels it had 28 more rounds against at full HP.
            heal = 1
        # enemy sentinels / gunners on a line into the core (R-TUR-02): two healers each before the hits pile up
        nsent = 0
        for i, (k, rr) in m.eturret.items():
            if rr == r and k in (K_SENT, K_GUN) and self.hits_core(i, k):
                nsent += 1
        # Only once the core has been hit: an unarmed sentinel is answered by s_defend (its kill pick) while the others
        # keep building. Branch head (raid off) vs TF puppet fano A: sentinel (7,6) r11 on a core diagonal, TF ammo 0,
        # the need of 3 took all three builders r12-r36 (two stood by the full core) with our first line unfinished;
        # harvester (1,8) died r31 before it linked, 1 harvester to TF's 4 by r40. TF's first shot came at r24. With
        # the raid on, the same need spawned two healers at r12/r13 (spawn_want, 278 -> 150 Ti): 40 Ti collected by r318.
        if nsent and r - self.last_hit < 12:
            heal = max(heal, min(7, 2 * nsent + 1))
        if heal != self.heal:
            log.dl(ct, "HEAL.need", heal, "hp=%d" % hp, "rate=%.1f" % rate)
            self.heal = heal
        # ---- pulse: titanium in stock turned into titanium collected (the first tiebreak, R-TIE-01) by building a
        # harvester again beside a receiver (its first stack goes out the round it is built, R-HAR-02; destroy is free
        # and takes its scale share off, R-DES-01). Pulsers = how many builders may do it now.
        keep = 0 if self.island else (260 if r < 900 else 40)
        if not self.island and r < 900:
            # before r900 on a map the enemy reaches, the stock left is the answer to a sentinel on our core at today's
            # prices: a counter-sentinel and a spike beside it (defense.act_turret) and one healer spawned on the ring
            # (spawn_want: builder + 150). A pulse turns a harvester price into one stack (10) and buys the same per Ti
            # from r900 on, so the stock above that is all it may take earlier. Server v138 TF lofoten B: 9,250 to
            # 1,680 collected at r462 and 2,164 Ti in hand; 17 pulses r463-472 (~110 each) left 247 (keep 260), TF's
            # sentinel (21,21) shot our core from r497 with 150-170 Ti in hand, our spike beside it came at r522 with
            # 41 Ti, the core died at r543.
            keep = max(keep, ct.get_sentinel_cost() + ct.get_spike_cost() + ct.get_builder_bot_cost() + 150)
        hc = ct.get_harvester_cost()
        pulse = 0
        if r >= 120 and ti >= keep + hc + 60:
            pulse = max(1, min(4, (ti - keep) // 300 + 1))
        if r >= 960 and ti >= hc:
            pulse = 4
        if pulse != self.pulse:
            log.dl(ct, "PULSE.need", pulse, "ti=%d" % ti, "cost=%d" % hc)
            self.pulse = pulse
        # a sealed core (no inlet a line can reach, mem.unseal_tiles): the enemy building whose removal gives most inlets
        # back rides on the stance word (the 5 threat slots churn with line / harvester reports: local puppet
        # mt137_hallands_A r135-r175, no wall report in them at any read)
        # Starved: no titanium delivered in the last STARVE rounds. Passive income is 10 every 4 rounds
        # (GameConstants), so a 4-round rise above it is a delivery (spending only hides one).
        self.ti_hist = (self.ti_hist + [ti])[-(PASSIVE_TITANIUM_INTERVAL + 1):]
        if len(self.ti_hist) > PASSIVE_TITANIUM_INTERVAL and self.ti_hist[-1] - self.ti_hist[0] > PASSIVE_TITANIUM_AMOUNT:
            self.last_in = r
        un = m.unseal_tiles(starved=r - self.last_in > STARVE)
        seal = m.xy(max(un, key=lambda i: (un[i], -m.ck(i)))) if un else None
        if seal != getattr(self, "seal", None):
            log.dl(ct, "CORE.seal", seal, "inlets_open=%d" % m.inlet_routes())
            self.seal = seal
        b.put_stance(ct, phase, self.since, home, heal, pulse, 1 if self.first_threat is not None else 0, seal)
        if m.ecore is not None and b.ecore() is None:
            b.put_ecore(ct, m.ecore)
        # ---- spawn
        self.track_spawns(ct, r)
        self.spawn(ct, r, ti, threat)
        # ---- ammo: Voltium only pays for ammunition; converting never costs a spawn
        try:
            v = ct.get_global_voltium()
            if v > 0 and ct.can_convert_ammo(v):
                ct.convert_ammo(v)
        except Exception:
            pass
        self.ammo_after = ct.get_global_ammo()

    def hits_core(self, t, k):
        m = self.mem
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

    def shooters(self, i):
        """Known enemy sentinels / gunners whose line reaches tile i (5 straight / 4 diagonal, gunner 3 / 2: as
        hits_core; facing unknown, so every line)."""
        m = self.mem
        out = []
        ix, iy = m.xy(i)
        for t, (k, _) in m.eturret.items():
            if k not in (K_SENT, K_GUN) or m.bt[t] != T_ENEMY:
                continue
            tx, ty = m.xy(t)
            dx, dy = ix - tx, iy - ty
            st, dg = (5, 4) if k == K_SENT else (3, 2)
            if (dx == 0 or dy == 0) and max(abs(dx), abs(dy)) <= st or abs(dx) == abs(dy) and abs(dx) <= dg:
                out.append(t)
        return out

    def raiders_out(self, r):
        """Fresh J_SIEGE claims on the enemy half (as RaidMixin.raid_out): our raiders out now."""
        m = self.mem
        ec = m.enemy_core_guess()
        if ec is None or m.core is None:
            return 0
        n = 0
        for (x, y, j) in self.board.claims(r, 2):
            if j == J_SIEGE and m.inb(x, y):
                i = m.idx(x, y)
                if m.core_d2(i, ec) < m.core_d2(i, m.core):
                    n += 1
        return n

    def alive(self, r):
        recent = sum(1 for s in self.spawn_rounds if r - s <= 2)
        return self.board.alive_claims(r) + recent

    def track_spawns(self, ct, r):
        """Which of our recent spawns died young. A builder last seen within d2 25 of the core cannot walk out of its
        sight (d2 36) in one step, so one missing from there died; it counts only if it was last seen hurt (a spike
        hits 12, a builder has 40: our own launcher hops from the ring are not deaths)."""
        if not self.watch:
            return
        p = ct.get_position()
        seen = {}
        for u in ct.get_nearby_units():
            if u in self.watch:
                try:
                    q = ct.get_position(u)
                    hurt = ct.get_hp(u) < ct.get_max_hp(u)
                    seen[u] = (q.x - p.x) ** 2 + (q.y - p.y) ** 2 if hurt else 99
                except Exception:
                    pass
        for u, (s0, d2) in list(self.watch.items()):
            if u in seen:
                if r - s0 > QUICK:
                    del self.watch[u]
                    self.fate.append(0)
                else:
                    self.watch[u] = (s0, seen[u])
            else:
                del self.watch[u]
                self.fate.append(r if d2 <= 25 else 0)
                if d2 <= 25:
                    log.dl(ct, "SPAWN.died", "age=%d" % (r - s0))
        self.fate = self.fate[-4:]

    def spawn(self, ct, r, ti, threat):
        if not ct.can_act():
            return
        cost = ct.get_builder_bot_cost()
        if ti < cost:
            return
        alive = self.alive(r)
        # the last two spawns died within QUICK rounds by the core (an enemy spike pocket on our ring): no replacement
        # for HOLD rounds unless none is left, or an enemy spike at home still has no spike of ours beside it and the
        # new builder can pay for one. Server v130/v133 top-5: Merch aland B spawns at (26,26)/(29,29) died after 5-6
        # rounds every ~24 rounds r468-r986 (30 builder deaths to home spikes, 1,758 Ti on 32 builders; agC/losses.md 5)
        f = self.fate
        if len(f) >= 2 and f[-1] and f[-2] and r - f[-1] < HOLD and alive >= 1 and \
                not (self.spike_open and ti >= cost + ct.get_spike_cost() + 50):
            return

        # an unanswered enemy spike at home: the side spike is paid before a new builder (server v113, the rounds
        # from an enemy spike's first kill to our side spike: we could pay a spike in 36% of them and spent most on
        # new builders, 151 Ti per 100 rounds; v111 96%, top teams 90-100%; experiments/2026-12-03-v16/answer_wait.py).
        # Builders killed by the spike were replaced at once; each also adds 20% to the spike's price.
        # The core is being shot and no builder of ours stands within 3 of it (all out on raids, siege or far ore):
        # one spawns now, past the spike hold and the builder cap; it starts on the ring, heals 4 a round for 1 Ti
        # and takes the kill path (s_healcore). Once it stands by the core this stops by itself. Branch head vs TF
        # puppet tjorn A seed 1 (v75 core after r190): sentinels (7,13)/(4,8)/(4,9) r734-745, our 3 builders 6-17
        # tiles out (two raiders), the hold kept the stock (71 -> 261) to r750, the first spawn at core 212, dead r759.
        # Server v136 TF aland A r323-347: 9 builders 9-27 tiles out, 444-671 Ti, the 8-builder cap: no spawn, 0
        # heals, four sentinels took the core 500 -> 0 in 24 rounds.
        m = self.mem
        alone = self.heal >= 3 and r - self.last_hit < 6 and ti >= cost + 10 and \
            not any(m.core_cheb(i, m.core) <= 3 for i in m.obot)
        # The core still drops by a heal's worth a round with the builders it has by it: one more healer. The ring of a
        # 2x2 core has 8 tiles a builder heals it from (heal: orthogonally adjacent only, docs/florent-docs.md 1028);
        # each heals HEAL_AMOUNT 4 a round for 1 Ti, and every 4 HP healed costs the attacker 10 * 4 / 18 = 2.2 ammo
        # more (SENTINEL_AMMO_COST per SENTINEL_DAMAGE): healers outlast an attacker's ammo. Local v16 vs v75 (bank/dev
        # 698 games): attacked losses healed the core 14.7 times in the 30 rounds after the first enemy sentinel stood
        # (won games 23.2) with 72 Ti in hand and 120 more coming in (experiments/2026-12-11-exp-a). Within the claim
        # slots only (N_CLAIM, below).
        near = sum(1 for i in m.obot if m.core_cheb(i, m.core) <= 3)
        more = self.heal >= 3 and r - self.last_hit < 6 and getattr(self, "rate", 0) >= GameConstants.HEAL_AMOUNT \
            and near < 8 and ti >= cost + 10
        if more and not alone:
            log.dl(ct, "SPAWN.healer", "ti=%d" % ti, "rate=%.1f" % self.rate, "near=%d" % near)
        alone = alone or more
        # one claim word per builder (N_CLAIM = 8, comms): with every claim slot live a new builder shares a slot with a
        # live one (its claims, heartbeat and the alive count all merge), and alive() (claims + recent spawns) never
        # reaches sentry.SENTRY_MAX = 12, so sentries and reinforcement raiders were spawned past it (local gotland A
        # vs v75 seed 1: 17 builders, 357 slot-sharing samples). No spawn then, but for a core under fire alone
        if alive >= N_CLAIM and not alone:
            return
        # zero income (no delivery for STARVE rounds: no harvester of ours feeds the core) with a builder alive to lay
        # one: the harvester's price is held ahead of a new builder (builder side: DefenseMixin.hold). Not for a core
        # under fire alone (a core kill ends the game) and not with no builder left (none could build the harvester).
        # Server v148 tiebreak losses: the stock reached a harvester's price plus the reserve in 14-64 of 1000 rounds
        # after enemy spikes killed our first harvesters (experiments/2026-12-04-v148econ/trap.txt)
        if not alone and alive >= 1 and r - self.last_in > STARVE and ti < cost + ct.get_harvester_cost():
            if getattr(self, "_zi_r", -99) <= r - 25:
                self._zi_r = r
                log.dl(ct, "ECON.zeroinc", "spawn", "ti=%d" % ti, "alive=%d" % alive)
            return
        # a sentry asked for by a builder whose ledger says it pays (sentry.py)
        post = None
        if not alone and not (self.spike_open and ti < cost + ct.get_spike_cost()):
            post = sentry.core_post(self.board, self.posts, r, alive)
        # a reinforcement raider asked for by a builder whose crisis check and calculator say it pays (raid.want_reinf);
        # it keeps a spike's price beyond the builder (its first act) and waits like a sentry for an open home spike.
        # Not while a threat is at home or the core needs heals (the builder budget's E4 rule, econ.spawn_want: that Ti
        # answers it). First try without it, local dovre vs v75 seed 1: a second raider at r68 on "cut" while v75's
        # rush was on our lines (want_reinf asks for none then either)
        reinf = None
        if not alone and post is None and not self.island and not self.home and self.heal == 0 \
                and ti >= cost + ct.get_spike_cost():
            reinf = raid.core_reinf(self.board, r, alive, self.last_reinf, self.raiders_out(r),
                                    getattr(self, "reinf_base", None))
        if alone:
            log.dl(ct, "SPAWN.alone", "ti=%d" % ti, "alive=%d" % alive)
        elif post is not None:
            log.dl(ct, "SPAWN.sentry", post, "ti=%d" % ti, "alive=%d" % alive)
        elif reinf is not None:
            log.dl(ct, "SPAWN.reinf", reinf[0], "why=%s" % raid.R_NAME.get(reinf[1], reinf[1]), "ti=%d" % ti,
                   "alive=%d" % alive)
        elif self.spike_open and alive >= 2 and ti < cost + ct.get_spike_cost():
            return
        elif not econ.spawn_want(self, r, ti, threat, cost, alive):
            return
        cx, cy = m.core
        # target in doubled coordinates (tile centre 2x+1): the enemy core's centre, else the map centre. The top-left
        # tile of the enemy core and (W // 2, H // 2) sit off the symmetric point by a tile, so the two seats measured
        # their ring tiles to different points (server-map v16 mirror games: first spawn tiles not symmetric, r1).
        ec = m.enemy_core_guess()
        tgt = (2 * ec[0] + 2, 2 * ec[1] + 2) if ec else (m.W, m.H)
        if self.heal >= 3:
            tgt = (2 * cx + 2, 2 * cy + 2)     # any ring tile will do
        if post is not None:
            tgt = (2 * post[0] + 1, 2 * post[1] + 1)   # the sentry post, in the same doubled coordinates
        elif reinf is not None:
            tgt = (2 * reinf[0][0] + 1, 2 * reinf[0][1] + 1)   # the ring tile toward the side it is sent to
        best, bd = None, None
        for dx in range(-1, 3):
            for dy in range(-1, 3):
                if 0 <= dx <= 1 and 0 <= dy <= 1:
                    continue
                x, y = cx + dx, cy + dy
                if not m.inb(x, y):
                    continue
                q = Position(x, y)
                if not ct.can_spawn(q):
                    continue
                d = (2 * x + 1 - tgt[0]) ** 2 + (2 * y + 1 - tgt[1]) ** 2
                if (self.spawned % 2) == 1 and post is None and reinf is None:
                    d = -d if self.spawned > 2 else d
                # never on a ring tile an enemy sentinel / gunner line reaches (R-TUR-02): server v147 Fable B dovre
                # r538-r997, 17 builders spawned at (24,29) beside enemy sentinel (23,28) each died within 8-13 rounds
                # (results.txt 3). Only a core under fire alone (the builder heals it) may take one, and only within
                # 2 of the shooter: a spike the builder lays beside it strikes it (8 neighbours, R-SPK-03)
                sh = self.shooters(m.idx(x, y))
                if sh and not (alone and any(m.cheb(m.idx(x, y), s) <= 2 for s in sh)):
                    continue
                if m.spike_danger(m.idx(x, y)):
                    # a ring tile an enemy spike reaches comes last: server v133 Fable lofoten A, spike (4,2) by the
                    # core (1,1); 9 builders spawned at (3,3) from r420 each died there 12 rounds later (~300 Ti)
                    d += 1 << 22
                d = (d, m.ckxy(x, y))       # equal tiles: the seat frame decides (mem.set_frame)
                if bd is None or d < bd:
                    best, bd = q, d
        if best is None:
            return
        uid = ct.spawn_builder(best)
        if uid is not None:
            self.watch[uid] = (r, 99)
        self.spawned += 1
        self.spawn_rounds.append(r)
        self.spawn_rounds = self.spawn_rounds[-6:]
        self.board.put_spawn(ct, self.spawned, r, post, reinf)
        if post is not None:
            self.posts[post] = r
        if reinf is not None:
            self.last_reinf = r
            self.reinf_base = self.raiders_out(r)
            self.board.clear_threat(ct, reinf[0][0], reinf[0][1])
