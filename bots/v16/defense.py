"""Defence domain of the v16 builder (DefenseMixin): threats on our pieces, the core and the core lines.
Owned store use: threat slots 3-7 (written by report() in builder.py and by the core), claim jobs J_DEF / J_HEAL /
J_MINE. Titanium: reserve() is the defence share every other domain leaves in the stock. Order in the chain:
s_safety, s_healcore, s_defend (and later s_holes). docs/build-v16-2026-12-02.md 7."""
from fcode import EntityType, GameConstants  # noqa: F401
from fcode import GameConstants as GC

import ledger
import log  # noqa: F401
import nav  # noqa: F401
from const import *  # noqa: F401,F403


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
        res = self.mob(ct, r, here)
        if res:
            return res
        am_healer = self.djob is not None and self.djob.get("k") == "heal"
        if need == 1 and not am_healer and m.core_cheb(here, m.core) > 8:
            return False                      # heal-back of a core nothing shoots (core.py): a builder near home only
        if self.guard():
            return False                      # the guard kills what shoots; healers only buy time
        # a sentinel or gunner on a line into the core and near this builder: up to three builders go and kill it
        # (hits 2 a round each, a spike beside it 3) instead of healing (4 a round against its 9). Local 186 games:
        # we killed 33% of enemy sentinels aimed at our core with 67.7 core heals and 0.6 builder hits each, 51 of 83
        # losses by core kill; server Clankers killed 26 of 26 with 8.7 hits each, 92% hit (sentinel_kill_how.py).
        # Only when the kill path acts now or on arrival (act_turret strict, below): without that the builder stood by
        # the sentinel doing nothing while the core died, healing none (server v118 Fable fano r275-299: 2 builders 3-7
        # tiles from the core, Ti 10-50, 0 heals, 0 hits; Cookie aland/fano, Merch tjorn the same, 28 shots = 500 HP).
        # A heal (4 HP for 1 Ti) holds one sentinel (9 a round) on the passive income alone. A walk to it is capped at
        # 4 steps over the straight distance (local fano B v75 r105-141: Ti 160-260, the one builder near went for the
        # sentinel, reached a hit only at r136, the core died in 36 rounds).
        # With the titanium for two spikes and heals besides, two builders still go even while the core drops 12+ a
        # round, the others heal: server v121 vs The Flotte Experience tjorn B r120-195, 320-350 Ti in hand, four
        # builders by the core healed 155 times, one spike, 3-5 sentinels killed the core in 70 rounds.
        kcap = 3 if need < 5 else 2
        dcl = [m.idx(x, y) for (x, y, j) in self.board.claims(r, 2, self.slot) if j == J_DEF and m.inb(x, y)]
        # A builder already beside it (2 steps or less) goes even while the core drops 12+ a round: local lofoten B vs
        # v75 (1e783ba) r814-818, two unhealed sentinels (20,26)/(21,26) on our core, our builder at (20,25) with 56-103
        # Ti walked on to heal (need 5, one healer came), the core died in 37 rounds; one spike at (20,25) hits both.
        # The kill path is run from here, and only what acts now or walks to act on arrival counts (act_turret
        # strict): a spike we can pay now, hits on a sentinel we have not seen healed, a counter-sentinel we can pay.
        # Anything else heals this round. The old gate (spike + 10 in hand, or 2 steps away) left most sentinels on our
        # core to the healers: server v130/v133 vs the top five (70 games), 77 enemy sentinels shot our core, 32 were
        # never hit; 17 of the unanswered or late ones had a builder within 8 and 20+ Ti under the spike + 10 (spike
        # 37-105 by then): TF tjorn B (14,10) r17-r133, Ti 36-57 against a spike of ~49, builders 2-4 tiles off, 276
        # core heals before the first hit at r134; TF fano B (12,7), TF lofoten A (4,3) r417-557 the same. And the gate
        # handed off without checking the kill path could act, so the builder neither hit nor healed: Cookie samso A
        # r619-642, our builder beside (1,9)/(0,8) with 17-57 Ti, 0 hits, 0 heals, the core 482 -> 0.
        owed = False
        tries = 0                             # at most two kill paths a round (CPU: each may walk a field)
        # the builder already on a kill keeps it past the cap (claims are read a round late): without this, three
        # builders took the same sentinel in one round, saw each other's claims the next and all went back to heal,
        # every other round (local TF puppet fano B (15,12) r124-r170: 0 heals, 0 spikes, the core 400 -> 0)
        cur = self.djob["t"] if (self.djob is not None and self.djob.get("k") == "def") else None
        # the turret this builder is already on comes first: in the map's order another turret within 8 took the
        # builder off its site walk (local senja B vs v75 seed 1 r183-r196, (14,17) / (19,16) / (18,16) by turns)
        for i, (k, rr) in sorted(m.eturret.items(), key=lambda kv: kv[0] != cur):
            if k not in (K_SENT, K_GUN) or r - rr > 5 or not self.hits_core(i, k):
                continue
            if not any(m.bk[j] == K_SPIKE and m.bt[j] == T_OWN for j in m.nb8(i)) and self.site_free(i, here):
                owed = True
            if tries < 2 and m.man(here, i) <= 8 and (i == cur or sum(1 for c in dcl if m.cheb(c, i) <= 1) < kcap) \
                    and self.ban.get(("kill", i), -1) <= r:
                tries += 1
                res = self.act_turret(ct, r, i, strict=True)
                if res:
                    self.djob = {"k": "def", "t": i, "kind": "turret", "t0": r}
                    self.mark(ct, "HEAL.kill", m.xy(i), "ti=%d" % ct.get_global_resources())
                    return res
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
                # heals leave the price of the spike owed to a sentinel on our core while the core can wait for it
                # (a heal is 1 Ti; a spike kills the sentinel in ~14 rounds, heals only hold it): server v133 TF tjorn B
                # r17-r133, the healers spent 276 Ti on core heals while the stock stayed 36-57 against a spike of ~49
                # (+10 asked; reached in 6 of the 117 rounds), the sentinel (14,10) shot 70 times and lived to r155.
                # Of 41 enemy sentinels we answered on the server, the spike beside them killed them in a median 14
                # rounds after it stood (r130/r133 top five).
                hp = 500
                try:
                    hp = ct.get_hp(m.bid[t]) if t in m.bid else 500
                except Exception:
                    pass
                keep = ct.get_spike_cost() if owed and hp >= 250 else 0
                # ... and the 2 Ti of each builder of ours on the kill of a sentinel on our core (claims a round old):
                # a hit takes 2 of its 40 HP for good, a heal gives back 4 of the 9 it takes each round. Server v139
                # TF fano A r60-r212: four builders 2-4 tiles from sentinels (1,3)/(1,4), 675 core heals, Ti 0-15
                # all the while, neither sentinel hit once (20 hits of 2 Ti kill one)
                if hp >= 150:
                    keep = max(keep, 2 * sum(1 for c in dcl if c in m.eturret and m.eturret[c][0] == K_SENT
                                             and r - m.eturret[c][1] <= 5))
                try:
                    if ct.get_global_resources() - 1 >= keep and ct.can_heal(p):
                        ct.heal(p)
                        self.stats["heal"] = self.stats.get("heal", 0) + 1
                except Exception:
                    pass
                return (c0, J_HEAL)
        ring = set()
        for t in foot:
            ring |= {v for v in self.stand_tiles(t) if v not in foot}
        # The core is being shot (need >= 3: 4+ HP a round) and the only walk to a safe ring tile crosses an enemy
        # spike's reach: the healer crosses (a spike hits 12 every 4 rounds; a builder with 28+ HP takes at most two
        # of them on a walk of a few tiles) and s_safety does not step it back while it does (djob "cross"). The goal
        # stays a safe ring tile, so it heals out of reach once there. Without this no healer came: server v137 Merch
        # dovre A r332-386, sentinel (3,8) on core (2,2), the safe ring tiles (2,1)/(3,1) reachable only through the
        # reach of enemy spikes (2,5)/(0,3); our builder at (1,7) 6 steps off walked away, 0 heals, 28 shots, core 500
        # -> 0 with 75-108 Ti in hand (go() refused the first step into a reach from a safe tile; s_safety).
        cross = self.heal_need >= 3 and ct.get_hp() >= 28
        if self.go(ct, ring, cross=cross):
            if cross and self.me(ct) in self.danger:
                self.djob["cross"] = r
            return (c0, J_HEAL)
        return False

    def mob(self, ct, r, here):
        """Every builder that can reach an enemy sentinel / gunner shooting our core hits it (2 HP for 2 Ti a hit) when
        the ledger says the kill comes before the core dies, or heals cannot hold the core; a spike / counter-sentinel
        we can pay now and that kills sooner is left to act_turret. Server v149 vs the top five: 6 of 18 losses were
        sentinel core kills; in 4 of them our builders hit the sentinels 0 times, our stock 15-34 Ti at the first core
        hit in 5 of 6 against a spike of ~48 (experiments/2026-12-04-v149health/sentinels.txt: Fable fano B r158-195,
        Merch aland B r540-565). Where they did hit (Merch dovre B (23,27), 20 hits) the sentinel died.
        Ledger (engine constants): the core loses SENTINEL_DAMAGE / SENTINEL_FIRE_COOLDOWN a round per sentinel (GUNNER_
        likewise) and gains HEAL_AMOUNT per healer; the turret loses BUILDER_BOT_ATTACK_DAMAGE per attacker (one per
        free orthogonal stand, from our builders in reach) less HEAL_AMOUNT if we saw it healed."""
        m = self.mem
        shooters = [(i, k) for i, (k, rr) in m.eturret.items()
                    if k in (K_SENT, K_GUN) and r - rr <= 5 and self.hits_core(i, k)]
        if not shooters:
            return False
        ti = ct.get_global_resources()
        dmg_in = sum(GC.SENTINEL_DAMAGE / GC.SENTINEL_FIRE_COOLDOWN if k == K_SENT else
                     GC.GUNNER_DAMAGE / GC.GUNNER_FIRE_COOLDOWN for i, k in shooters)
        healers = sum(1 for (x, y, j) in self.board.claims(r, 2, self.slot) if j == J_HEAL)
        heal_in = GC.HEAL_AMOUNT * healers
        chp = GC.CORE_MAX_HP
        try:
            c = m.core_tiles(m.core)[0]
            if c in m.bid:
                chp = ct.get_hp(m.bid[c])
        except Exception:
            pass
        core_left = chp / (dmg_in - heal_in) if dmg_in > heal_in else 10 ** 6
        # heals alone (ours and this builder's) cannot hold: they only delay the core's death
        no_hold = dmg_in > heal_in + GC.HEAL_AMOUNT
        lines = [(i, k) for i, (k, rr) in m.eturret.items() if k in (K_SENT, K_GUN) and r - rr <= 30]
        dcl = [m.idx(x, y) for (x, y, j) in self.board.claims(r, 2, self.slot) if j == J_DEF and m.inb(x, y)]
        cur = self.djob["t"] if (self.djob is not None and self.djob.get("k") == "def") else None
        for t, k in sorted(shooters, key=lambda s: (s[0] != cur, m.man(here, s[0])))[:3]:
            if t in m.vis and m.bt[t] != T_ENEMY:
                continue
            # stands orthogonally next to it, out of enemy spike reach (stand_tiles) and off every other turret's line
            goals = {v for v in self.stand_tiles(t) if not any(j != t and self.on_line(j, kj, v) for j, kj in lines)}
            if here in goals or self.adjacent(here, t) and not any(j != t and self.on_line(j, kj, here)
                                                                    for j, kj in lines):
                steps = 0
            else:
                w = nav._walk(m, here, goals, None, 3000, self.danger) if goals else None
                if w is None:
                    continue
                steps = w[1]
            thp = GC.SENTINEL_MAX_HP if k == K_SENT else GC.GUNNER_MAX_HP
            try:
                if t in m.bid:
                    thp = ct.get_hp(m.bid[t])
            except Exception:
                pass
            healed = self.turret_healed(ct, r, t)
            # attackers: our builders that reach a stand before the core dies, one per stand tile
            ours = 1 + max(sum(1 for b in m.obot if m.man(b, t) - 1 < core_left), sum(1 for c in dcl if c == t))
            att = min(max(1, len(goals | ({here} if steps == 0 else set()))), ours)
            net = GC.BUILDER_BOT_ATTACK_DAMAGE * att - (GC.HEAL_AMOUNT if healed else 0)
            if net <= 0:
                continue
            kill_at = steps + -(-thp // net)
            if not (kill_at < core_left or (no_hold and steps < core_left)):
                continue
            # a spike / counter-sentinel we can pay now and that kills sooner: act_turret builds it instead
            nspk = sum(1 for j in m.nb8(t) if m.bk[j] == K_SPIKE and m.bt[j] == T_OWN)
            if nspk < 2 and ti >= ct.get_spike_cost() and self.site_free(t, here) and \
                    steps + 1 + -(-thp // GC.SPIKE_DAMAGE) * GC.SPIKE_FIRE_COOLDOWN <= kill_at:
                return False
            if k == K_SENT and (ti >= ct.get_sentinel_cost() or self.gun_ok(ct, ti)) and \
                    steps + 1 + -(-thp // GC.SENTINEL_DAMAGE) * GC.SENTINEL_FIRE_COOLDOWN <= kill_at:
                return False
            self.djob = {"k": "def", "t": t, "kind": "turret", "t0": r}
            if steps == 0:
                p = m.pos(t)
                if ti >= GC.BUILDER_BOT_ATTACK_COST and ct.can_fire(p):
                    ct.fire(p)
                    if t in getattr(self, "ehp", {}):
                        self.ehp[t][3] = True
                    self.mark(ct, "DEF.mob", "hit", m.xy(t), "hp=%d" % thp, "att=%d" % att, "kill=%d" % kill_at,
                              "core=%d" % min(core_left, 9999), "ti=%d" % ti)
                else:
                    self.mark(ct, "DEF.mob", "wait", m.xy(t), "ti=%d" % ti)
                return (t, J_DEF)
            if self.go(ct, goals):
                self.mark(ct, "DEF.mob", "walk", m.xy(t), "steps=%d" % steps, "kill=%d" % kill_at,
                          "core=%d" % min(core_left, 9999), "ti=%d" % ti)
                return (t, J_DEF)
        return False

    def on_line(self, j, k, v):
        """Tile v on a line enemy turret j (sentinel / gunner) fires along (hits_core's geometry)."""
        m = self.mem
        jx, jy = m.xy(j)
        vx, vy = m.xy(v)
        dx, dy = vx - jx, vy - jy
        st, dg = (5, 4) if k == K_SENT else (3, 2)
        if dx == 0 or dy == 0:
            return 0 < max(abs(dx), abs(dy)) <= st
        return abs(dx) == abs(dy) and abs(dx) <= dg

    def s_safety(self, ct, r):
        here = self.me(ct)
        if here not in self.danger:
            return False
        # a spike job stays in reach (act_spike's risky_ok wants HP >= 28) until two strikes are taken: at HP <= 16
        # the next two strikes of one spike (12 each, docs 1119) kill, and it leaves like any other builder (H12)
        if self.djob is not None and self.djob.get("k") == "def" and self.djob.get("kind") == "spike" \
                and ct.get_hp() > 16:
            return False
        # a healer crossing a spike's reach to a safe ring tile of the shot core (s_healcore) walks on
        if self.djob is not None and self.djob.get("k") == "heal" and self.djob.get("cross", -9) >= r - 1 \
                and self.heal_need >= 3:
            return False
        m = self.mem
        # the first safe step in seat-frame order (m.nb4, mem.set_frame); a set's order is the absolute tile index
        for v, k in m.nb4(here):
            if m.walkable(v) and v not in self.danger and ct.can_move(CARD[k]):
                ct.move(CARD[k])
                self.mark(ct, "SAFE.out")
                return (v, J_DEF)
        # no safe side (H12, experiments/2026-12-04-ideas/batch10.md): server losses, 14 builders stood on one tile in
        # an enemy spike's reach from the first strike to death, 13 of them with no build; v153 7 of 7 had no safe side
        # and 5 had a way out in 2-3 steps (Merch dovre A (19,25): south (19,26) in reach, (19,27) out). A step inside
        # the reach is struck no more than standing (a spike strikes its 8 tiles every 4 rounds), so the first step of
        # the shortest walk out is taken even when it is in reach. Breadth-first over 4 sides (a builder walks only
        # N/E/S/W, docs 990), up to 4 steps, known walkable tiles with no builder; then the same with our own barriers
        # passable, the one on the first step destroyed (free, no action cooldown, docs 1040). Run each round in
        # reach, so the walk goes on from where it stands. Never a spike / harvester / launcher of ours.
        # only in an enemy spike's reach (the 14 deaths): a launcher's pick-up tiles or a turret's line do not strike
        # a builder standing still the same way, and a raider holding by its raid spike there walked off into a dead
        # end the enemy closed with a spike (local aland A vs v75 seed 1, r50-55: our raid spike then destroyed)
        et = m.eturret
        if not any(et[j][0] == K_SPIKE for j in m.nb8(here) if j in et) and \
                not (here in et and et[here][0] == K_SPIKE):
            return False
        occ = m.obot | set(m.ebot)
        dz = self.danger
        env, bk, bt = m.env, m.bk, m.bt
        for dig in (False, True):
            prev = {here: None}
            front = [here]
            goal = None
            for _ in range(4):
                nxt = []
                for u in front:
                    for v, k in m.nb4(u):
                        if v in prev or v in occ or env[v] == E_UNK:
                            continue
                        if not (m.walkable(v) or (dig and bk[v] == K_BAR and bt[v] == T_OWN)):
                            continue
                        prev[v] = u
                        if v not in dz:
                            goal = v
                            break
                        nxt.append(v)
                    if goal is not None:
                        break
                if goal is not None or not nxt:
                    break
                front = nxt
            if goal is None:
                continue
            path = [goal]
            while prev[path[-1]] != here:
                path.append(prev[path[-1]])
            v = path[-1]
            d = next(k for w, k in m.nb4(here) if w == v)
            p = m.pos(v)
            cut = bk[v] == K_BAR and bt[v] == T_OWN
            if cut:
                if not ct.can_destroy(p):
                    continue
                ct.destroy(p)
                bk[v] = K_NONE
            self.mark(ct, "SAFE.dig" if dig else "SAFE.out2", m.xy(here), "->", m.xy(goal), "steps=%d" % len(path),
                      "cut=%d" % cut, "hp=%d" % ct.get_hp())
            if ct.can_move(CARD[d]):
                ct.move(CARD[d])
                return (v, J_DEF)
            return (here, J_DEF)
        if getattr(self, "_sboxed", None) != (here, r // 20):
            self._sboxed = (here, r // 20)
            self.mark(ct, "SAFE.boxed", m.xy(here), "hp=%d" % ct.get_hp())
        return False

    # ================================================================ 2 defence: one ranked list of threats
    def reserve(self, ct, r, spike=False, econ=False):
        """Titanium the economy leaves untouched while enemies are at home: the price of one counter-sentinel. Without
        it the sentinel squads of v15/RUSHT met us with 19-50 Ti in hand (dev games b062/b101, build doc 5).
        While an enemy spike on our pieces has no spike of ours beside it, the price of one spike stays too (spike=True:
        the spike answer itself does not keep it): server v114/v115 could pay that spike in 0.67/0.53 of the rounds
        it waited, top teams 0.91-1.00, and spent most of the wait on harvesters (212 per 100 rounds, v115;
        experiments/2026-12-03-v16/answer_wait.py).
        econ=True: the spend is a harvester or its own chain; it does not keep the zero-income hold (hold)."""
        base = 0
        if self.alarm >= 100 and self.gun_now(r):
            # dev b072 B vs v15: 17 harvesters to 9 and ahead on titanium, lost at r246 to two healed sentinels with
            # 122 Ti in hand against a 138 one. Not on a race map (no enemy can reach us, race()): there the reserve
            # only stopped the last pulses (local b48 vs v75, seed 1: pulsing stopped at r980 with 79 Ti, the
            # harvester at 29 plus a 55 reserve; 11,000 collected against 11,070, the same in all six b48 games)
            # Only while an enemy sentinel / gunner is known now (gun_now): the alarm keeps a turret 25 rounds after
            # its last sight, and server v148 tiebreak losses held this price over the harvester's (trap.txt: stock
            # >= harvester price 103-443 rounds, >= harvester + this reserve 14-114)
            base = min(220, ct.get_sentinel_cost() + 10)
        if not spike and self.spike_need:
            base += ct.get_spike_cost()
        if not econ:
            base += self.hold(ct, r)
        return base

    def gun_now(self, r):
        """An enemy sentinel / gunner is known now: seen within a report's age (4 rounds, Builder.threats) or in a fresh
        turret report."""
        m = self.mem
        if any(k in (K_SENT, K_GUN) and r - rr <= 4 for k, rr in m.eturret.values()):
            return True
        return any(kind == TH_TURRET for kind, t, d in self.threats(r))

    def hold(self, ct, r):
        """Zero income (econ.earning False: no harvester of ours feeds the core): the price of a harvester is held
        ahead of every spend that is not a harvester or its own chain (those pass reserve(econ=True)); the passive
        2.5 Ti a round is then the only way back to income. Server v148 tiebreak losses (experiments/2026-12-04-
        v148econ): enemy spikes killed our first harvesters at r39-65 in 8 of 13, and after that heals, dead-line
        rebuilds, our spikes / mines and the defence reserve took the passive income: the stock reached a harvester's
        price plus the reserve in 14-64 of 1000 rounds and the economy never came back (Coreflood samso B 430 Ti
        collected all game, Fable lofoten A 120).
        Not while our core is under fire (core_fire: the core's heal need at FIRE_NEED or more) or an enemy sentinel /
        gunner is known now with a turret alarm on the core (alarm >= 100, threat_list hits_core): a core kill ends
        the game at once, an empty economy only loses the tiebreak at r1000."""
        if self.earning() or self.core_fire() or (self.alarm >= 100 and self.gun_now(r)):
            return 0
        if r - getattr(self, "ti_in", r) <= self.STARVE_IN:
            # the stock showed a delivery within STARVE_IN rounds (note_stock): income comes in, whatever this
            # builder's memory says. earning() reads the builder's own map, and the raider (and a builder just spawned)
            # does not see our home lines: server v150 / v152 vs TF A held a harvester's price on the raider all game
            # (local puppet tf150_* r1-r276, ECON.zeroinc every 25 rounds by builder 1 in the enemy half while the
            # core collected), raider heals below 45 Ti 48 (v149) -> 8 / 14, our raid in the enemy half r100-r400 died
            # out and the two core kills (lofoten, hallands) became losses (experiments/2026-12-04-tfA)
            return 0
        if self.cut_only():
            # a cut, not a dead economy: a standing harvester of ours waits behind a lost conveyor (3 Ti from feeding
            # the core again), so the hold would keep back the spike answer that frees the line (user 2026-12-04 19:0x
            # "버퍼링"). Server v150 vs v149 same seats after the hold went in: Merch A 4 -> 0, TF A 6 -> 3. Only here:
            # read into econ.earning() for every caller it flipped 4 local games W -> L, 0 L -> W (sE37 vs sE39).
            if getattr(self, "_cut_mk", -99) <= r - 25:
                self._cut_mk = r
                self.mark(ct, "ECON.cutonly", "n=%d" % len(self.mem.broken))
            return 0
        h = ct.get_harvester_cost()
        if getattr(self, "_zi_r", -99) <= r - 25:
            self._zi_r = r
            self.mark(ct, "ECON.zeroinc", "hold=%d" % h, "ti=%d" % ct.get_global_resources())
        return h

    STARVE_IN = 40     # rounds with no delivery seen in the stock before the hold (the core's spawn hold, core.STARVE)

    def note_stock(self, ct, r):
        """Once a turn: a rise of the global stock above the passive income (PASSIVE_TITANIUM_AMOUNT every
        PASSIVE_TITANIUM_INTERVAL rounds) over that interval is a delivery to the core (the core's own test, core.py
        last_in; spending only hides one). ti_in starts at the first turn, so a new builder holds nothing for
        STARVE_IN rounds."""
        h = getattr(self, "ti_hist", [])
        h = (h + [ct.get_global_resources()])[-(GC.PASSIVE_TITANIUM_INTERVAL + 1):]
        self.ti_hist = h
        if not hasattr(self, "ti_in"):
            self.ti_in = r
        if len(h) > GC.PASSIVE_TITANIUM_INTERVAL and h[-1] - h[0] > GC.PASSIVE_TITANIUM_AMOUNT:
            self.ti_in = r

    def spare(self, ct, r):
        """Titanium a spend outside reserve() may use: the stock less the zero-income hold."""
        return ct.get_global_resources() - self.hold(ct, r)

    def inlet(self, i):
        """i is one of the 8 tiles orthogonally beside our 2x2 core (a line ending there feeds the core)."""
        m = self.mem
        return m.core is not None and any(m.man(i, c) == 1 for c in m.core_tiles(m.core))

    def spike_holds(self, i):
        """Enemy spike on tile i: 2 when a harvester tile of ours (standing or lost) on our half is beside it, 1 when only
        a lost line tile of ours is (m.broken), else 0."""
        m = self.mem
        if m.core is None:
            return 0
        res = 0
        ec = None
        for j in m.nb8(i):
            if j in m.harv and (j in m.broken or (m.bk[j] == K_HARV and m.bt[j] == T_OWN)):
                if ec is None:
                    ec = m.enemy_core_guess() or ()
                if not ec or m.core_d2(j, m.core) <= m.core_d2(j, ec):
                    return 2
                res = 1
            elif j in m.broken:
                res = 1
        return res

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
            lost = self.spike_holds(i) if k == K_SPIKE else 0
            # a spike does not move: one that killed our pieces is remembered until seen gone (the pieces that gave us
            # sight of it are dead, so it is rarely seen again; 25 rounds unseen dropped it while it held the line)
            if r - rr > (150 if lost else 25):
                continue
            if k == K_SPIKE:
                if lost:
                    # an enemy spike beside a line tile or harvester of ours it has killed (m.broken): it holds that
                    # piece dead, but own_assets() leaves broken tiles out, so once its kills were done it left this
                    # list. Server v130/v133 vs top 5 (70 games, scratchpad agB/spikecls.py): 334 of 1,088 enemy spikes
                    # by our core or lines got no spike of ours beside them in their life (median life 387 rounds with
                    # Ti for a spike in hand most of the time, 222 without), 119,000 spike-rounds on our lost lines;
                    # r50-400 our harvesters killed 207 vs theirs 113, 95% beside an enemy spike, 40% of those ore
                    # tiles never rebuilt in 300 rounds, the spike living a median 59 rounds more (scratchpad
                    # expan/afterspike.py). Beside a harvester tile of ours (standing or lost) on our half it ranks with
                    # a turret by our pieces (55: any builder within reach goes, not only the nearest free one).
                    add(i, "spike", 55 if lost >= 2 else 50)
                # ... and one that holds our trunk -- the line tiles beside it (or under it) carry at least half of
                # our standing Ti harvesters -- shuts most of our income, as a spike on an inlet shuts all of it
                # (90 below). Server v155 lofoten B vs Merch (1f53e278 g2): spike (22,19) on our trunk r330-r373
                # cut 4 of 7 harvesters (collected 2,730 -> 2,940 r340-r400) while the stock (278 at r340) went to
                # side spikes on two spikes by single harvesters first; spikes (25,23)/(26,23) on the trunk into
                # the core from r619/r643 cut 6 of 7, nothing collected r650 to the core's death at r756.
                # counted before our pieces die too: urgency by what will die, not by what is dead (health check
                # 79dfc193 / 6e44d9f5: lines beside a new enemy spike died 5 rounds after it, at urgency 50)
                if lost or self.near_assets(i, assets, 1):
                    own = sum(1 for h in m.harv if m.env[h] == E_TI and m.bk[h] == K_HARV and m.bt[h] == T_OWN
                              and h not in m.broken)
                    cut = self.cut_rate(i, under=True) // ledger.RATE
                    if cut >= 2 and 2 * cut >= own:
                        add(i, "spike", 90)
                if self.near_assets(i, assets, 1) or self.near_core(i, 3):
                    add(i, "spike", 50)
                elif self.near_assets(i, assets, 2):
                    add(i, "spike", 30)
                elif self.near_core(i, 8) and any(j in m.ore and m.env[j] == E_TI for j in m.nb8(i)):
                    # an enemy spike on our home ore holds it after our harvesters there died: answered like one on
                    # our pieces (server v119 Clankers lofoten A: spike (6,6) beside ore (5,5)-(5,6), placed ~r45,
                    # healed by a builder at (6,5), alive at r200; our three harvesters died at r49, income stopped at
                    # r75 at 260; top teams vs Clankers r300 880-1,180, us 310: experiments/2026-12-04-v16)
                    add(i, "spike", 45)
            elif k == K_LAU:
                if self.near_assets(i, assets, 3):
                    add(i, "turret", 30)
            else:
                if self.hits_core(i, k):
                    add(i, "turret", 100)
                elif self.near_assets(i, assets, 3):
                    add(i, "turret", 60)
        # an enemy spike whose 8 tiles touch one of our core's inlets (or the core) shuts every line that would come in
        # there, so it ranks with a sealed inlet's wall (90) and passes the "own job first" filters of s_defend
        # (self.inspk: tile -> urgency it had before). Server v150-v153 vs top 5 (experiments/2026-12-04-ideas
        # batch4.md): 210 such spikes in losses, our side spike on 53% (median 31 rounds after), 154 unanswered for 30
        # rounds with Ti, a builder within 3 tiles and a safe side tile mostly there; in wins 32 of 35 (median 11).
        # Not while a line of ours comes in on an inlet out of every enemy spike's 8 tiles: titanium still flows.
        self.inspk = {}
        if m.core is not None:
            core = set(m.core_tiles(m.core))
            spk = [j for j, (k, _) in m.eturret.items() if k == K_SPIKE]
            fed = any(self.inlet(j) and m.bt[j] == T_OWN and m.bk[j] in (K_CONV, K_SPLIT) and
                      not any(m.cheb(j, s) <= 1 for s in spk) for c in core for j, _ in m.nb4(c))
            if not fed:
                for i in spk:
                    if i in out and out[i][1] == "spike" and out[i][0] < 90 and \
                            any(j in core or self.inlet(j) for j in m.nb8(i)):
                        self.inspk[i] = out[i][0]
                        add(i, "spike", 90)
        # our core sealed: every inlet behind enemy buildings (mem.inlet_routes 0, mem.unseal_tiles). No line
        # can feed the core until one goes, so these rank above the opening ore walk (s_defend: first) and a relink.
        # Server v137 Fable lofoten A: barriers on 6 of 8 inlets r46-r81 (the other two in the map corner behind
        # them), none hit and no spike beside them r81-r349, 170 Ti collected r50-r400 (theirs 6,280); local puppet
        # mt137_hallands_A (base 063c3aa): 6 inlet barriers r88-r130, 0 hits in 660 rounds while 114 conveyors went
        # in, 190 collected to r1000. They reached the builders only as core reports (urgency 25), when at all.
        # The core sees the whole ring (vision r2 36) and names one tile (board.seal); a builder adds the ones its own
        # sight gives (stale memory far off, so only while the core says sealed).
        seal = self.board.seal()
        self.unseal = set()
        self.unstarve = set()
        if seal is not None and m.inb(seal[0], seal[1]):
            self.unstarve = set(m.unseal_tiles()) | {m.idx(seal[0], seal[1])}
            # ... and every enemy building on our ring this builder knows of: the core names one tile, and when its
            # stands are blocked (enemy builders parked on them) the builder bans it (DEF.far) and had nothing else.
            # Local v16 vs the ring-barrier probe (lofoten A): the named (0,3) had its one outer stand under a parked
            # probe builder, DEF.far r74 and r150, the first hit came at r154 on (2,3)
            self.unstarve |= {i for i in m.ebuild if self.near_core(i, 1) and m.bt[i] == T_ENEMY
                              and m.bk[i] not in (K_NONE, K_MINE, K_CORE)}
            # self.unseal (read by econ: the lines keep their reserve while sealed) only when no inlet is open; a core
            # only starved (mem.unseal_tiles starved, an inlet still open) leaves the economy as it was
            if m.inlet_routes() == 0:
                self.unseal = self.unstarve
        for t in self.unstarve:
            add(t, "wall", 90)
        for i, (k, rr) in m.ebuild.items():
            if r - rr > 30:
                continue
            if self.inlet(i):
                # an enemy building on one of our 8 core inlets takes that inlet's 10 Ti a round: server v124 vs
                # AlphaDuck aland A, barriers on 7 of 8 inlets by r150 ((2,3),(2,4),(3,2),(4,2),(3,5),(4,5),(5,4)), 880
                # collected at r160 and 880 at r1000 (84 conveyors built in the dead rounds, scratchpad r124mid)
                add(i, "wall", 60)
            elif i in m.net or (i in m.ore and self.near_core(i, 8)) or self.near_core(i, 1):
                add(i, "wall", 25)
        # an enemy builder seen placing spikes (mem.see_spikers) within 4 of our pieces, lines or lost line tiles: 55,
        # 60 from its second spike. Server v153 Coreflood hallands: three such builders placed 87 spikes that killed
        # 336 of our pieces, 12 damage taken in all; one stood still 74 of 230 rounds beside our lines while our 5 home
        # builders never went to it (35 only one tile from a standing piece; experiments/2026-12-04-ideas batch1 H1).
        # Below a sentinel site on our core (60, listed first for the same builder) and a turret on the core (100).
        self.spk_t = {}
        lost = list(m.broken) if m.spiker else ()
        for i, uid in m.ebot.items():
            if self.near_core(i, 2):
                add(i, "bot", 55)
            elif self.near_assets(i, assets, 1):
                # one that has stood 2+ rounds on or beside our pieces builds from there (the spiker rule below): 55,
                # so a builder leaves its line for it and act_bot puts a spike beside it before its first spike.
                # Server v155 lofoten B vs Merch (1f53e278 g2): an enemy builder stood on our conveyor (22,20) by our
                # harvester (22,21) from r278 (hp 16) while our builder laid a line beside it (r283-r289); its first
                # spike (21,20) at r293 and (22,19) at r299 cut 4 of 7 harvesters' trunk until r401
                pk = m.epark.get(uid)
                add(i, "bot", 55 if pk is not None and pk[0] == i and r - pk[1] >= 2 else 35)
            # an enemy builder one step from a stand of an open sentinel site on our core (sent_sites): before, nothing
            # answered it until the sentinel stood and shot. Server d147-d152 (experiments/2026-12-04-sentdef): 140
            # enemy sentinels shot our core; their builder was in our sight a median 36 rounds before building (126 of
            # 140 3+ rounds), 125 tiles were empty ground, our builder within 5 tiles in 130, our spike beside the tile
            # at its birth in 2. It stood on its build stand a median 1 round: the answer has to come on the walk in.
            if not any(m.bk[j] == K_SPIKE and m.bt[j] == T_OWN for j in m.nb8(i)) and self.sent_sites(i):
                add(i, "site", 60)
                # a spiker standing on a sentinel site keeps its spiker standing (cap 2, the opening pass): batch14 I2
                e = m.spiker.get(uid)
                if e is not None and r - e[3] >= 2:
                    self.spk_t[i] = e
                continue
            # only while it stands (2+ rounds on one tile, where it builds from): a walking one was chased tile by tile
            # and the chaser left its line (local fano A vs v75 seed 1, H1 first cut 7ad48d1: builder 889640730 took
            # spiker (9,6) over its fresh spike (8,6) at r29 and followed it r35-r49 instead of going back to its ore
            # at r38 as the base did; won r135 in the base, core lost r483; dovre B W -> L alike)
            e = m.spiker.get(uid)
            if e is not None and r - e[3] >= 2 and \
                    (self.near_assets(i, assets, 4) or any(m.cheb(i, b) <= 4 for b in lost)):
                add(i, "bot", 60 if e[0] >= 2 else 55)
                self.spk_t[i] = e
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
            elif kind == TH_BOT and not any(m.bk[j] == K_SPIKE and m.bt[j] == T_OWN for j in m.nb8(t)) and \
                    self.sent_sites(t):
                add(t, "site", 60)
        # equal scores in s_defend go to the first listed: turrets / spikes, then walls, then bots (the order the
        # sources are read above), and within one kind the seat-frame order (mem.set_frame), not the order the engine
        # listed the pieces in (absolute)
        rank = {"spike": 0, "turret": 0, "wall": 1, "site": 2, "bot": 3}      # a site before a spiker (both 60)
        return sorted(((u, t, kind) for t, (u, kind) in out.items()), key=lambda x: (rank[x[2]], m.ck(x[1])))

    CAP = {"spike": 2, "turret": 3, "wall": 2, "bot": 1, "site": 1}

    def sent_sites(self, e):
        """Open sentinel sites of our core an enemy builder on tile e can build on after at most one step: tiles on a
        sentinel line to one of our core tiles (hits_core: 5 straight / 4 diagonal, r2 32, docs/florent-docs.md 1092),
        buildable empty ground (not ore, no unit), with e on one of its stands or one step from one (Manhattan 2 or
        less: builds are orthogonal only, docs 1004, and a builder moves one tile a round), not yet covered by a spike
        of ours. Only on our half: e within Chebyshev 6 of our core (sentinel reach 5 + its stand; all 140 measured
        stands were within 6)."""
        m = self.mem
        if m.core is None or m.core_cheb(e, m.core) > 6:
            return []
        ec = m.enemy_core_guess()
        if ec is not None and m.core_d2(e, ec) <= m.core_d2(e, m.core):
            return []
        core = set(m.core_tiles(m.core))
        ex, ey = m.xy(e)
        out = []
        for dy in (-2, -1, 0, 1, 2):
            for dx in (-2, -1, 0, 1, 2):
                if abs(dx) + abs(dy) > 2 or not m.inb(ex + dx, ey + dy):
                    continue
                s = m.idx(ex + dx, ey + dy)
                if s == e or s in core or s in m.ebot or s in m.obot or m.env[s] != E_EMPTY or m.bk[s] != K_NONE:
                    continue
                # a site with our spike beside it is covered: a sentinel there and its stand's builder take the spike
                if any(m.bk[j] == K_SPIKE and m.bt[j] == T_OWN for j in m.nb8(s)):
                    continue
                if self.hits_core(s, K_SENT):
                    out.append(s)
        return out

    def s_defend(self, ct, r):
        m = self.mem
        here = self.me(ct)
        tl = self.threat_list(r)
        self.alarm = max([u for u, t, kind in tl] or [0])
        # a sentinel / gunner on our core keeps the spike's price too (reserve): server v133 TF samso B r92-r111, the
        # sentinel (22,14) on our core from r92, a builder by it from r93; the stock (110-190) went to two builders
        # (r92, r94), mines and our own sentinel at (4,11) (r101), the spike beside it stood at r112
        self.spike_need = any((kind == "spike" and u >= 45 or kind == "wall" and u >= 60 or kind == "turret" and u >= 100)
                              and not any(m.bk[j] == K_SPIKE and m.bt[j] == T_OWN for j in m.nb8(t)) for u, t, kind in tl)
        if not tl:
            if self.djob is not None and self.djob["k"] == "def":
                self.djob = None
            return False
        dclaims = [m.idx(x, y) for (x, y, j) in self.board.claims(r, 2, self.slot) if j == J_DEF and m.inb(x, y)]
        cur = self.djob["t"] if (self.djob is not None and self.djob["k"] == "def") else None
        first = self.job is not None and self.job["k"] == "ore" and not self.earning()
        cands = []
        # a chain one or two conveyors from done is finished first (two rounds, a few Ti): local b208 A topr, the
        # builder of (6,5) left for a launcher at r4 with one conveyor to go, the next one healed a side spike from r17
        # on after taking the same chain, and the harvester stood unlinked to the core kill at r306 (0 Ti collected)
        j = self.job
        near_done = self.busy_chain() and j.get("path") is not None and len(j["path"]) <= 2 and \
            ct.get_global_resources() >= 2 * ct.get_conveyor_cost()
        # ... for those two rounds only: the job stays a short chain while the builder repairs, raids or waits, and the
        # rule then held it off every threat under 100 for good. Local v16 (af13246) vs TF / Merch puppets, 46 games
        # (scratchpad agS, debug marks): the most common skip of an enemy spike beside our harvester before our side
        # spike (213 builder-rounds within 8 tiles); tf136 fano A: one builder 2 tiles from spike (5,11) on our
        # harvester skipped it 166 rounds with 20-60 Ti (side spike after 169 rounds), hallands A (10,8) 20 rounds.
        if near_done:
            if getattr(self, "_nd", (None, 0))[0] is not j:
                self._nd = (j, r)
            near_done = r - self._nd[1] <= 2
        self.inwhy = {}
        for u, t, kind in tl:
            # an inlet spike (threat_list: self.inspk) passes the "own job first" filters below like a threat at 100;
            # inwhy: the filter that held it off before (its old urgency), for the DEF.inletspike mark
            u0 = self.inspk.get(t)
            hot = u >= 100 or u0 is not None
            if near_done and not hot:
                continue
            if u0 is not None and near_done:
                self.inwhy[t] = "near_done"
            dd = m.man(here, t)
            if dd > (30 if u >= 100 else 22 if u >= 50 else 12):
                continue
            if self.ban.get(("far", t), -1) > r or self.ban.get(("noact", t), -1) > r:
                continue
            # an enemy spike or turret by our pieces that nobody answers yet goes to the nearest free builder
            # the current target stays ours: with `t != cur` here a non-guard builder more than 5 away dropped its
            # target the round after picking it and took it again the round after that (local lofoten A CUTT r101-139:
            # (4,1) <-> (5,7) every round, no side spike; the spike lived 290 rounds 2 tiles from our core; server
            # v119 Clankers aland/dovre/fano: spikes 2 tiles from our core lived 600-900 rounds)
            free = (kind in ("spike", "turret") or t in self.spk_t) and dd <= 22 and (t == cur or (
                not any(m.cheb(c, t) <= 2 for c in dclaims) and self.nearest_free(r, t, dd)))
            if self.busy_chain() and u < 50 and dd > 6 and not free:
                continue
            # no harvester of ours feeds the core yet: the builder on its way to an ore keeps going unless a turret
            # hits the core (local fano A vs TOPR: ore picked r2, spike answers from r5, first harvester r53; server
            # v131 TF fano A: 20 Ti collected in 131 rounds, two of our three Ti ores never built, core killed r131)
            # ... but not past an enemy spike holding a lost piece of ours: that spike is why nothing feeds the core, so
            # waiting for income first waits forever (local v16 vs Clankers puppet fano A: spike (2,6) on our only
            # line from r24, two builders picked it at r26-29, took ore jobs at r30 and skipped it from then on; it
            # lived to r110 on the server, 80 Ti collected in 1000 rounds)
            # A turret on a core line (100) that has not hit the core yet (heal need 0: the core raises it on the first
            # hit, 4ff69d5) waits too: it fires only on Voltium ammo, and the builders off the first line answer it.
            # Local base (ca25403) vs TF puppet tf137 fano A: the builder of (1,8) (harvester r7, chain of 5) left for
            # the unarmed sentinel (7,6) at r11 and stood at (5,5)/(5,6) to r22 while the guard hit it; the spike (2,9)
            # took the unlinked harvester, 0 Ti collected to r80. Server v137 TF fano A: the same sentinel r9, first
            # shot r23, 10 Ti collected all game, core killed r136.
            # ... nor past a spiker within 5 steps (threat_list): it is the one that kills the line being built
            if first and (not hot or kind == "turret" and not self.heal_need) and \
                    not (kind == "spike" and self.spike_holds(t)) and t not in self.unstarve and \
                    not (dd <= 5 and t in self.spk_t):
                continue
            if u0 is not None and first and not self.spike_holds(t) and t not in self.inwhy:
                self.inwhy[t] = "first"
            # ... except an enemy spike on a harvester of ours on our half (spike_holds 2) within 5 steps: the builder is
            # at home then, not on enemy-side duty, and goes back to it once the side spike stands (act_spike gives it up
            # while ours is whole). Local v16 (af13246) vs TF puppet tf140 lofoten A: the raider stood at (5,25) with
            # 42-170 Ti 3 tiles from enemy spike (5,22) on our harvester for 435 rounds (side spike after 435 rounds);
            # siege skips were 1,245 of the builder-rounds within 8 tiles before our side spike in 46 puppet games.
            # ... and an enemy builder walking up to a sentinel site of our core within 5 steps (sent_sites): local aland
            # A vs v75 r420-424, the one builder by our core (a raid reinforcement 2-4 tiles from the enemy builder)
            # walked off to the raid, the four sentinels went up at r424-435 and killed the core at r449
            if self.siege_member() and (not hot or dd > 8) and \
                    not (kind == "spike" and dd <= 5 and self.spike_holds(t) >= 2) and not (kind == "site" and dd <= 5):
                continue
            # roles: the guard answers every threat; the others only threats on the core or within 5 tiles (dev game
            # b151 B vs v15: all builders in spike fights, 1-3 harvesters for 250 rounds against 12), or one that
            # nobody answers and they are the nearest free builder to
            if not self.guard() and u < 55 and dd > 5 and not free:
                continue
            if u0 is not None and t not in self.inwhy:
                self.inwhy[t] = "siege" if self.siege_member() else "role" if (
                    not self.guard() and u0 < 55 and dd > 5 and not free) else "rank"
            cap = 5 if u >= 100 else 3 if t in self.unstarve else 2 if t in self.spk_t else self.CAP.get(kind, 2)
            if t != cur and sum(1 for c in dclaims if m.cheb(c, t) <= 2) >= cap:
                continue
            sc = u - dd + (15 if t == cur else 0)
            cands.append((sc, t, kind, u))
        # best score first (ties: the order of the list). When the first cannot be acted on this round the second is
        # tried too (two a round at most, CPU: each may walk a field); the job moves to it only if it acts. A target
        # the builder has failed to act on for a whole enemy spike strike cycle in a row (no site, every safe stand in
        # another enemy spike's reach and HP under 28, no titanium and nothing to heal...) is set aside for one cycle.
        # Before, only a DEF.far banned a target: the builder kept the one it could not act on (+15 for the current
        # one) and never tried the others. Health check: sognefjord A, one builder at (7,18) on enemy spike (5,14) for
        # 250 rounds with 15-135 Ti (5 buildable sites, every safe stand inside another enemy spike's reach, HP under
        # 28); andoya A 100 rounds on (1,9); sognefjord 4 builders still r500-r900 while Ti rose 152 -> 1,067. A ban on
        # the first failure was too soon: a side spike just built is tended from the next round on (local fano B vs
        # v75 seed 1 r53-r55: two builders banned spike (2,10) the round our side spike stood, neither tended it).
        cands.sort(key=lambda c: -c[0])
        if not hasattr(self, "dfail"):
            self.dfail = {}
        job0 = self.djob
        for n, (sc, t, bk, u) in enumerate(cands[:2]):
            if t != cur:
                self.djob = {"k": "def", "t": t, "kind": bk, "t0": r}
                if n == 0:
                    self.mark(ct, "DEF.pick", bk, m.xy(t), "score=%d" % sc)
            if n == 0:
                job0 = self.djob
            self.far = False
            # a turret on our core is worth the long walk round: local lofoten B vs v75 (1e783ba) r810-848, two
            # sentinels beside our core (20,26)/(21,26), three builders 9-12 tiles off all DEF.far (detour over 10),
            # 93-250 Ti, the core died in 37 rounds
            self.detour_cap = 10 if u < 100 else 30
            if bk == "spike":
                res = self.act_spike(ct, r, t)
            elif bk == "turret":
                res = self.act_turret(ct, r, t)
            elif bk == "bot":
                res = self.act_bot(ct, r, t)
            elif bk == "site":
                res = self.act_site(ct, r, t)
            else:
                res = self.act_hit(ct, r, t)
            self.detour_cap = None
            if res:
                self.dfail.pop(t, None)
                if n > 0:
                    self.mark(ct, "DEF.pick", bk, m.xy(t), "score=%d" % sc)
                if t in self.inspk and (t != cur or n > 0):
                    self.mark(ct, "DEF.inletspike", m.xy(t), "pick=1", "was=%d" % self.inspk[t],
                              "held=%s" % self.inwhy.get(t, "-"))
                return res
            if self.far:
                self.ban[("far", t)] = r + 30
                self.mark(ct, "DEF.far", bk, m.xy(t))
                if job0 is not None and job0.get("t") == t:
                    job0 = None
                continue
            f0 = self.dfail.get(t)
            f0 = r if f0 is None or f0[1] < r - 1 else f0[0]
            self.dfail[t] = (f0, r)
            if r - f0 >= SPIKE_STRIKE:
                self.ban[("noact", t)] = r + SPIKE_STRIKE
                self.dfail.pop(t, None)
                self.mark(ct, "DEF.noact", bk, m.xy(t))
                if job0 is not None and job0.get("t") == t:
                    job0 = None
        self.djob = job0
        return False

    def nearest_free(self, r, t, dd):
        """No other free builder (idle, or on an ore / pulse / repair job; its claimed tile as where it is, one round
        old: the store is read a round late, docs/turn-order-probe-2026-12-02.md) is nearer to t by 2 or more."""
        m = self.mem
        busy = (0, J_PULSE, J_FIX) if not self.earning() else (0, J_ORE, J_PULSE, J_FIX)   # see s_defend: first ore
        for (x, y, j) in self.board.claims(r, 2, self.slot):
            if j in busy and m.inb(x, y) and m.man(m.idx(x, y), t) < dd - 1:
                return False
        return True

    def act_hit(self, ct, r, t):
        """Enemy wall (barrier / harvester / conveyor on our line, home ore or core ring). A builder hit is 2 damage
        for 2 Ti (docs/florent-docs.md 1430): a barrier (30 HP, 3 Ti base) costs us 30 Ti to clear, and a heal gives 4
        HP for 1 Ti, so a tended wall never falls to hits. Server v122 vs 13-17 (r0-400): AlphaDuck lofoten B 272 hits
        on barriers by our core (income 270 all game, theirs 10,220), Sheeesh fano B 282 hits on one healed harvester
        (our income 60 at r250, theirs 1,390). Our spike beside it first (12 every 4 rounds on the wall and on its
        healer, kept for the walls built again); hits only with nobody tending it and titanium to spare."""
        m = self.mem
        here = self.me(ct)
        p = m.pos(t)
        if t in m.vis and m.bt[t] != T_ENEMY:
            m.eturret.pop(t, None)
            m.ebuild.pop(t, None)
            return False
        nspk = sum(1 for j in m.nb8(t) if m.bk[j] == K_SPIKE and m.bt[j] == T_OWN)
        # a wall that seals our core (self.unseal): nothing else the stock buys brings titanium in while it stands, so
        # no reserve is kept from its spike, and the hits need only their own 2 Ti. The passive 10 per 4 rounds
        # (docs/florent-docs.md 943) pays one hitter's 2 a round: a barrier (30 HP) is down in 15 rounds and one inlet
        # is open again (puppet mt137_hallands_A, base 063c3aa: Ti 0-99 r90-r750, under the harvester price + 30, no hit)
        seal = t in self.unstarve
        keep = 0 if seal else self.reserve(ct, r, spike=True)
        if not seal and self.wall_round(ct, r, t, nspk):
            self.far = True                   # the pick sets it aside 30 rounds; the orphan reroute lays the way round
            return False
        hit_pick = False
        if nspk == 0 and ct.get_global_resources() >= ct.get_spike_cost() + keep:
            # spike or hits, by price: builder hits cost 1 Ti per HP (BUILDER_BOT_ATTACK_DAMAGE 2 for
            # BUILDER_BOT_ATTACK_COST 2) on one wall, and lose to any healer (4 a round); one spike of ours hits every
            # enemy building and builder in its 8 tiles for 12 every 4 rounds (docs/florent-docs.md 1121, 1708). The
            # spike goes up when the HP of the enemy walls one site touches is at least its price, or when no hit can
            # land (no stand, or tended); else the hits below take the wall for less. Server v152 vs the top five:
            # 105 enemy barriers by our core (Chebyshev 5) stood 17,091 barrier-rounds, 74 killed with 609 hits;
            # Merch hallands B 9 barriers by our core 7,829 rounds, 0 hits, 130 Ti collected all game (scratchpad
            # ebar.py). On a sealed core (no inlet route open: mem.inlet_routes 0) an inlet tile is a site too: no line
            # can use it while the walls stand, and the corner pocket a seal leaves is often the only free side.
            whp, nw = self.wall_site_hp(ct, t)
            stands = self.stand_tiles(t)
            ring = self.near_core(t, 1)
            tended = self.turret_healed(ct, r, t) if ring else any(m.man(i, t) == 1 for i in m.ebot)
            if whp >= ct.get_spike_cost() or not stands or tended:
                self._wnote = ("walls=%d" % nw, "hp=%d" % whp, "price=%d" % ct.get_spike_cost(),
                               "stands=%d" % len(stands), "tended=%d" % int(tended))
                res = self.spike_beside(ct, t, "DEF.wallspike",
                                        inlet_ok=seal and m.inlet_routes() == 0, hop=("wall", self.wall_rate(t, seal)))
                self._wnote = ()
                if res:
                    return res
            else:
                hit_pick = True
            if hit_pick and self.ban.get(("wallhit", t), -1) <= r:
                self.ban[("wallhit", t)] = r + 20
                self.mark(ct, "DEF.wallhit", m.xy(t), "walls=%d" % nw, "hp=%d" % whp, "price=%d" % ct.get_spike_cost())
        # a sealing wall whose every stand is in an enemy spike's reach is answered by our spike beside it only
        # (mem.safe_stand 1); its price is kept from the economy meanwhile (econ: reserve while sealed)
        # ... and with no spike site either, the wall is let go for a while (self.far: the pick bans it 30 rounds) so the
        # builder goes back to the lines it can fix. Local H11 (c4ce3e9) vs the Pantheon puppet lofoten B: (25,24) named
        # from r91 while starved, its stands under enemy spikes and no spike site, one builder held it ~800 rounds,
        # 140 Ti collected in 1,000 rounds (base 4f12a50: 7,190, core kill r892)
        if seal and not self.stand_tiles(t):
            self.far = True
            return False
        # On our core ring a wall is tended only when a heal is seen (turret_healed: its HP rose, or held after our
        # hit), not for an enemy builder parked beside it: local v16 vs a ring-barrier probe (lofoten A, scratch
        # ringw), 7 barriers on our ring r45-r65 with probe builders standing beside them and never healing, our
        # builders picked the sealing wall from r67 and never hit it (tended), 280 Ti collected in 1,000 rounds with
        # 800-2,300 Ti in hand.
        ring = self.near_core(t, 1)
        tended = self.turret_healed(ct, r, t) if ring else any(m.man(i, t) == 1 for i in m.ebot)
        if tended and ring:
            self.far = True                   # healed: hits lose to heals (2 against 4 a round); the spike above is the answer
            return False
        # hits picked over the spike as cheaper (above) need only their own price: the stock already held the spike's
        if tended or ct.get_global_resources() < (2 if seal or hit_pick else ct.get_harvester_cost() + 30):
            return False
        if self.adjacent(here, t):
            if ring:
                self.hit_turret(ct, t)
            elif ct.can_fire(p):
                ct.fire(p)
                self.mark(ct, "DEF.hit", m.xy(t), "k=%d" % m.bk[t])
            return (t, J_DEF)
        stands = self.stand_tiles(t)
        if ring:
            # an enemy builder parked on a stand of a ring wall: builders hit buildings only (docs/florent-docs.md
            # 1016), so the free stands are walked to and, with none reachable, the parked builder gets our spike
            # beside it (act_bot). Local v16 vs the ring-barrier probe (lofoten A): (1,3)'s one stand (1,4) and (0,3)'s
            # outer stand (0,4) held by parked probe builders, two of our builders walked (0,6)-(1,7) r75-r144.
            free = {v for v in stands if v not in m.ebot}
            if free and self.def_go(ct, free, "wall", self.wall_rate(t, seal), 2):
                return (t, J_DEF)
            blk = [v for v in stands if v in m.ebot]
            if blk:
                res = self.act_bot(ct, r, min(blk, key=lambda v: m.man(here, v)))
                if res:
                    return res
            self.far = True
            return False
        hp = self.WALL_HP.get(m.bk[t], GC.BARRIER_MAX_HP)
        if self.def_go(ct, stands, "wall", self.wall_rate(t, seal), hp):
            return (t, J_DEF)
        return False

    def walk_field(self, here):
        """Walked steps (safe tiles only) from here to every tile, once a round."""
        m = self.mem
        ck = (m.round, here)
        if getattr(self, "_wfield", (None, None))[0] != ck:
            self._wfield = (ck, nav.walk_dist_field(m, here, 3000, self.danger))
        return self._wfield[1]

    def keep_pick(self, key, r, cands):
        """The site picked for key in the last two rounds, when it is still among cands (site -> score, the sites still
        in reach) and no other scores better (else None): a walk on a shortest way to it brings it one step nearer a
        round and no other site more, so it stays best unless the map changed; ties keep it. A site re-picked every
        round from the builder's current tile flips between ties as it walks, and the builder circles: local senja B
        vs v75 seed 1 r173-r196, a builder 1-4 steps from sentinel (14,17) on our core walked (11..14,18..19) for 24
        rounds, its spike / gunner site changing every step, 2 spikes and 0 gunners with 1,350-1,570 ammo and 117-285
        Ti, the core 464 -> 0."""
        if not hasattr(self, "picks"):
            self.picks = {}
        pk = self.picks.get(key)
        if pk is not None and r - pk[1] <= 2 and pk[0] in cands and cands[pk[0]] <= min(cands.values()):
            return pk[0]
        return None

    WALL_HP = {K_BAR: GC.BARRIER_MAX_HP, K_HARV: GC.HARVESTER_MAX_HP, K_CONV: GC.CONVEYOR_MAX_HP,
               K_SPLIT: GC.SPLITTER_MAX_HP, K_SPIKE: GC.SPIKE_MAX_HP, K_SENT: GC.SENTINEL_MAX_HP,
               K_GUN: GC.GUNNER_MAX_HP, K_LAU: GC.LAUNCHER_MAX_HP}

    def def_go(self, ct, goals, kind, lam, keep, **kw):
        """A defence walk that may ride launchers (hop.route) when the rounds it saves are worth the launcher's price:
        hop_lam = lam, the Ti a round the threat costs us while unanswered; hop_ti = the stock after the zero-income
        hold (spare) less keep, the price of the action at the end (act_turret's rule). User 2026-12-04 20:3x: "그정도로
        급한일 있으면 타도돼 근데 ... 비용 비교해서". Only act_turret hopped in defence before. Mark DEF.hop when a hop
        starts (job kind, ride / build, eta, the walk's rounds when route gave them, lam)."""
        m = self.mem
        hop_ti = max(0, self.spare(ct, m.round) - keep) if lam and lam > 0 else 0
        h0 = getattr(m, "_hop", None)
        ok = self.go(ct, goals, hop_ti=hop_ti, hop_lam=lam if hop_ti else None, **kw)
        h1 = getattr(m, "_hop", None)
        if ok and h1 is not None and h1 is not h0:
            res = getattr(m, "_hop_res", None) or {}
            self.mark(ct, "DEF.hop", kind, res.get("act"), "eta=%d" % res.get("eta", -1), "walk=%d" % res.get("walk", -1),
                      "lam=%.1f" % lam, "ti=%d" % hop_ti)
        return ok

    def cut_rate(self, e, under=False):
        """Ti a round enemy spike e keeps from us: the standing Ti harvesters beside it plus those upstream of our belt
        tiles (standing or lost) beside it, at ledger.RATE each (10 every 4 rounds). under: e's own tile too (a spike
        built on a belt tile of ours it killed)."""
        m = self.mem
        up = set()
        for j in (list(m.nb8(e)) + [e] if under else m.nb8(e)):
            if m.bt[j] == T_OWN and m.bk[j] == K_HARV and j not in m.broken:
                up.add(j)
            elif (m.bt[j] == T_OWN and m.bk[j] in (K_CONV, K_SPLIT)) or j in m.broken:
                up |= ledger._upstream(m, j, T_OWN, lambda h: h not in m.broken)
        return ledger.RATE * sum(1 for h in up if m.env[h] == E_TI)

    def wall_rate(self, t, seal):
        """Ti a round enemy wall t keeps from us: on a sealed core every standing Ti harvester of ours (no line reaches the
        core), else the harvesters upstream of our conveyors pointing into t."""
        m = self.mem
        if seal:
            return ledger.RATE * sum(1 for h in m.harv if m.env[h] == E_TI and m.bk[h] == K_HARV and m.bt[h] == T_OWN)
        up = set()
        for v, d in m.nb4(t):
            if m.bk[v] == K_CONV and m.bt[v] == T_OWN and m.bdir[v] == (d + 2) % 4 + 1:
                up |= ledger._upstream(m, v, T_OWN, lambda h: h not in m.broken)
        return ledger.RATE * len(up)

    def wall_site_hp(self, ct, t):
        """(HP, count) of the enemy buildings one spike tile beside t touches, the best such tile: what builder hits
        would pay (1 Ti per HP) for the walls that one spike takes. HP read when in sight, else the kind's max HP."""
        m = self.mem
        best = (0, 0)
        for s in m.nb8(t):
            if not m.buildable(s) or s in m.ebot or s in m.obot or m.env[s] in (E_TI, E_VOLT):
                continue
            hp = n = 0
            for j in m.nb8(s):
                if m.bt[j] != T_ENEMY or m.bk[j] not in self.WALL_HP:
                    continue
                h = self.WALL_HP[m.bk[j]]
                bid = m.bid.get(j)
                if bid is not None and j in m.vis:
                    try:
                        h = ct.get_hp(bid)
                    except Exception:
                        pass
                hp += h
                n += 1
            if (hp, n) > best:
                best = (hp, n)
        return best

    def wall_round(self, ct, r, t, nspk):
        """Enemy wall t in front of our line (a conveyor of ours points into it): going round it is cheaper than
        breaking it. Break: our spike beside it (its price, the wall dead after ceil(HP / 12) strikes 4 rounds apart)
        or builder hits (1 Ti per HP, 2 HP a round), the cheaper, plus the line's income lost meanwhile. Round: a new
        belt from beside the feeder to the core ring / a connected belt with t blocked (detour_len: buildable tiles out
        of enemy spike reach), one conveyor price and one round a tile, plus the income lost over those rounds. Engine
        numbers: docs/florent-docs.md 1121, 1708 (spike 12 every 4), 1430 (hit 2 for 2 Ti), conveyor price live. The
        way round is laid by econ's orphan reroute (ECON.reroute) once the harvester has had no path; this only keeps
        builders and titanium off a wall that costs more to break (user 2026-12-04 19:5x: "부수는 것보다 돌아가는 게
        싸면 돌아간다"). With our spike beside it already standing, the break is paid and nothing is skipped."""
        m = self.mem
        if nspk or self.near_core(t, 1):
            return False
        feeders = [v for v, d in m.nb4(t) if m.bk[v] == K_CONV and m.bt[v] == T_OWN and m.bdir[v] == (d + 2) % 4 + 1]
        if not feeders:
            return False
        hp = self.WALL_HP.get(m.bk[t], GC.BARRIER_MAX_HP)
        bid = m.bid.get(t)
        if bid is not None and t in m.vis:
            try:
                hp = ct.get_hp(bid)
            except Exception:
                pass
        up = set()
        for v in feeders:
            up |= ledger._upstream(m, v, T_OWN, lambda h: h not in m.broken)
        inc = ledger.RATE * len(up)
        if not inc:
            return False                      # nothing flows into it: neither is worth a Ti
        sdmg, srel = GC.SPIKE_DAMAGE, GC.SPIKE_FIRE_COOLDOWN
        spike = ct.get_spike_cost() + srel * -(-hp // sdmg) * inc
        hits = hp + (hp / GC.BUILDER_BOT_ATTACK_DAMAGE) * inc
        brk = min(spike, hits)
        best = None
        for v in feeders:
            alt, _ = self.detour_len(v, t)
            if alt is not None and (best is None or alt < best):
                best = alt
        if best is None:
            return False
        n = best + 1
        rnd = n * ct.get_conveyor_cost() + n * inc
        if rnd >= brk:
            return False
        if self.ban.get(("wallround", t), -1) <= r:
            self.ban[("wallround", t)] = r + 30
            self.mark(ct, "ECON.wallround", m.xy(t), "conv=%d" % n, "round=%d" % rnd, "break=%d" % brk,
                      "harv=%d" % len(up))
        return True

    def spike_beside(self, ct, t, tag, own=False, healers=(), inlet_ok=False, hop=None):
        """Our spike on a tile beside enemy building t (Chebyshev 1; not ore, not a tile whose block would cut a walk or a
        line), built from a tile orthogonally next to it within 12 steps. (t, J_DEF) when built or walking there.
        own: also on a tile holding our own conveyor / launcher / barrier / splitter, destroyed first (destroy is free,
        docs/florent-docs.md 1040), free tiles before them. For a turret shooting our core: local hallands A vs CUTT
        (1e783ba), sentinel (2,7) on our core from r609, its 8 neighbours a wall, an enemy spike, its healer's tile, our
        launcher and three of our conveyors; one spike on the only free tile (12 every 4 rounds) lost to the healer's 4 a
        round, the core died at r697 with 1,000+ Ti banked."""
        m = self.mem
        here = self.me(ct)
        best, bsc, bstand = None, None, None
        # for a turret on our core the steps are walked ones (round the danger), not Manhattan: local lofoten B vs v75
        # r811-818, a tile 5 away by Manhattan stood behind both sentinels' fire lines, our builder walked off to it
        field = self.walk_field(here) if own else None
        cands = {}
        covs = {}
        oncore = [i for i, (k, rr) in m.eturret.items() if k in (K_SENT, K_GUN) and m.round - rr <= 5
                  and self.hits_core(i, k)] if own else []
        for s in m.nb8(t):
            mine = own and m.bt[s] == T_OWN and m.bk[s] in (K_CONV, K_LAU, K_BAR, K_SPLIT)
            # not the tile we stand on (no build there, act_bot alike): stepping off to a stand of it made another
            # site the nearest, and back (local v16 vs the ring-barrier probe, lofoten A: (4,2)/(4,3) r70-r160)
            if s == here or s in m.ebot or s in m.obot or m.env[s] in (E_TI, E_VOLT):
                continue
            if not mine and not m.buildable(s):
                continue
            cut = self.cuts(s, line=not mine)
            if cut and not own:
                continue
            # our own spike would close the inlet it is there to open; for a turret on our core (own) an inlet is the
            # last choice, not none: a sentinel beside the core often has inlets as its only free neighbours. Server
            # v141 TF hallands A r265-293: sentinel (2,0) on core (1,1), its free neighbours (1,0)/(3,1) both inlets,
            # Ti over the spike price in 28 of 28 rounds, no spike, core 382 -> 0 (one inlet closed, destroy is free)
            inl = self.inlet(s) and not inlet_ok
            if inl and not own:
                continue
            stands = self.stand_tiles(s)
            if not stands:
                continue
            dist = min(m.man(here, v) if field is None else field.get(v, 99) for v in stands)
            # one spike hits all 8 tiles round it (R-SPK-03): the tile touching most enemy buildings first (AlphaDuck's
            # inlet barriers stand in pairs on a core side: a core corner tile reaches two sides' inlets)
            hits = sum(1 for j in m.nb8(s) if (m.bt[j] == T_ENEMY and m.bk[j] not in (K_NONE, K_CORE)) or j in m.ebot)
            # a tile that splits our walks only for a turret on our core, and only when no other is within 4 steps: local
            # lofoten B vs v75 (1e783ba) r811-818, the tiles by (20,25) beside both sentinels split a corridor, the one
            # left had its only stand round their fire lines, our builder walked past them to heal
            # for a turret on our core the walk comes before the count of enemy pieces round the site: each round
            # walked is a shot on the core, a second piece hit is a bonus (local senja B vs v75 seed 1 r173: our
            # builder 1 step from a stand of (14,18) beside sentinel (14,17) walked off to (15,16), 10 steps, for its
            # 3 neighbours against 2; it came back and built only at r180)
            steps = dist + (4 if cut else 0) + (3 if mine else 0)
            # healers: the enemy builders beside a healed turret. One spike strikes 3 a round on the turret against a
            # healer's 4 a heal (docs/florent-docs.md 1119, 1430), so it never falls while its healer lives: the site
            # that also reaches the healer's tile comes before a shorter walk (server d147-d152: 41 of 140 sentinels
            # on our core healed, 336 heals, every healer Chebyshev 1 from its sentinel; experiments/2026-12-04-sentdef)
            hh = sum(1 for j in healers if m.cheb(j, s) <= 1)
            # H10 (user 2026-12-04 21:2x): v75 stands its sentinels on our core in waves of 3-8 within 10-20 rounds; in
            # all 13 core-kill losses of local E48 (HEAD 92827ee) a free tile touched 2-3 of them at the wave's peak,
            # our spike touched 1 in 12 (experiments/2026-12-04-ideas/batch7.md). One spike strikes all 8 tiles
            # (docs/florent-docs.md 1092), so a site touching one more turret on our core is worth 4 steps: a live
            # sentinel puts 9 a round on the core, 36 over 4 rounds, against one more spike's price and scale step.
            # Only turrets shooting our core count (walls / conveyors do not: the senja B r173 lesson above holds).
            cov = max(1, sum(1 for j in oncore if m.cheb(j, s) <= 1))
            sc = (0, int(inl), -hh, steps - 4 * (cov - 1), -hits) if field is not None else (int(mine), int(inl), -hits, steps)
            cands[s] = (sc, stands, steps)
            covs[s] = cov
            if bsc is None or sc < bsc:
                best, bsc, bstand = s, sc, stands
        keep = self.keep_pick(("spk", t), m.round, {s: v[0] for s, v in cands.items() if v[2] <= 12})
        if keep is not None:
            best, bsc, bstand = keep, cands[keep][0], cands[keep][1]
        if best is None or cands[best][2] > 12:
            return False
        self.picks[("spk", t)] = (best, m.round)
        if here in bstand:
            q = m.pos(best)
            if m.bk[best] != K_NONE and m.bt[best] == T_OWN and ct.can_destroy(q):
                ct.destroy(q)
            if ct.can_build_spike(q):
                ct.build_spike(q)
                self.mark(ct, tag, m.xy(best), "vs", m.xy(t), "healers=%d/%d" % (
                    sum(1 for j in healers if m.cheb(j, best) <= 1), len(healers)), "cov=%d" % covs.get(best, 1),
                    *getattr(self, "_wnote", ()))
                log.dot(ct, q, (255, 0, 0))
                return (t, J_DEF)
            return False
        if hop is not None and self.def_go(ct, bstand, hop[0], hop[1], ct.get_spike_cost()):
            return (t, J_DEF)
        if hop is None and self.go(ct, bstand):
            return (t, J_DEF)
        return False

    def turret_healed(self, ct, r, t):
        """An enemy turret we have seen healed in the last 12 rounds: its HP rose, or did not drop after our hit. An
        enemy builder beside it is not enough: server v130/v133 vs the top five, an enemy builder stood beside 30 of 74
        sentinels on our core for most of their wait, and 10 of the 41 we hit were healed after our first hit (TF
        parks builders by its sentinels: TF lofoten A (4,3) r417-557, builder (4,4) beside it, 1 heal in 92 rounds after our
        first hit). With "healed"
        read from the neighbour our builder beside it neither hit it nor healed (Cookie samso A r619-642)."""
        m = self.mem
        if not hasattr(self, "ehp"):
            self.ehp, self.eheal_seen = {}, {}
        bid = m.bid.get(t)
        if bid is not None:
            try:
                hp = ct.get_hp(bid)
            except Exception:
                hp = None
            if hp is not None:
                prev = self.ehp.get(t)
                if prev is not None and prev[2] == bid and r - prev[1] <= 3 and (hp > prev[0] or (prev[3] and hp >= prev[0])):
                    self.eheal_seen[t] = r
                self.ehp[t] = [hp, r, bid, False]
        return self.eheal_seen.get(t, -99) >= r - 12

    def hit_turret(self, ct, t):
        p = self.mem.pos(t)
        if ct.can_fire(p):
            ct.fire(p)
            if t in getattr(self, "ehp", {}):
                self.ehp[t][3] = True
            self.mark(ct, "DEF.hit", self.mem.xy(t), "k=%d" % self.mem.bk[t])
            return True
        return False

    def site_free(self, t, here):
        """A tile beside t a spike of ours could stand on, with a safe stand next to it that a safe walk from here
        reaches (spike_beside's site test): none, nothing to save the spike's price for. Once a round per t."""
        m = self.mem
        key = (m.round, t)
        if getattr(self, "_site", (None, None))[0] == key:
            return self._site[1]
        goals = set()
        for s in m.nb8(t):
            if s in m.ebot or s in m.obot or m.env[s] in (E_TI, E_VOLT) or not m.buildable(s):
                continue
            goals |= self.stand_tiles(s)
        ok = False
        if goals:
            ok = here in goals or nav._walk(m, here, goals, None, 3000, self.danger) is not None   # safe walks only
        self._site = (key, ok)
        return ok

    def act_turret(self, ct, r, t, strict=False):
        """Enemy sentinel / gunner / launcher: our sentinel on its line when we hold ammo, our spike beside it, hits.
        strict (called by s_healcore while the core is shot): only an action now, or a walk that acts on arrival; any
        waiting returns False and the builder heals instead."""
        m = self.mem
        here = self.me(ct)
        if t in m.vis and m.bt[t] != T_ENEMY:
            m.eturret.pop(t, None)
            return False
        healed = self.turret_healed(ct, r, t)
        nspk = sum(1 for j in m.nb8(t) if m.bk[j] == K_SPIKE and m.bt[j] == T_OWN)
        ti = self.spare(ct, r)      # the zero-income hold (hold) is 0 while this turret fires on our core
        # a spike on any tile beside it (Chebyshev 1), built from a safe tile orthogonally next to that tile (builds are
        # orthogonal only, docs/florent-docs.md 1004); two beside it: 6 a round on it and 12 every 4 on each healer,
        # where builder hits (2 for 2 Ti) are lost against a healer's 4 a heal (dev b34 A: 46 hits on a healed
        # sentinel). Top teams' server games: Clankers puts a spike beside 73% of enemy sentinels aimed at its core,
        # the first within 5 rounds; v16 needed to stand orthogonally next to the sentinel and did 9% locally
        # (experiments/2026-12-03-v16/sentinel_answer.py).
        # At the spike's price, not 10 over it: server v133 TF tjorn B r17-r133, Ti 36-57 against a spike of ~49 (at
        # or over it in 53 of the 117 rounds, over it + 10 in 6) while sentinel (14,10) shot our core; Fable fano B
        # (11,15) Ti reached the ~47 price at r195, + 10 only at r203 (the core died at r205). Prices estimated from
        # the replay's building counts (scratchpad agA/save.py).
        # a healed one gets our gunner first (7 a round against a healer's 4; a spike's 3 a round loses to one heal):
        # server v141 TF dovre A (4,5) r550-584, two spikes of ours beside it, 21 TF heals on it, alive at the core kill
        if healed and m.bk[t] == K_SENT and self.gun_ok(ct, ti):
            cs = self.counter_sentinel(ct, r, t, gun_only=True)
            if cs:
                return cs
        if nspk < 2 and ti >= ct.get_spike_cost():
            oncore = self.hits_core(t, m.bk[t])
            hl = tuple(j for j in m.nb8(t) if j in m.ebot) if healed else ()
            res = self.spike_beside(ct, t, "DEF.sentspike" if oncore and m.bk[t] == K_SENT else "DEF.spike_by_turret",
                                    own=oncore, healers=hl)
            if res:
                return res
        # beside an unhealed one we hit it now (2 for 2 Ti) instead of walking off to a counter-sentinel tile we cannot
        # pay for yet: local lofoten B vs v75 r814-817, our builder at (20,25) beside an unhealed sentinel on our core
        # (spike 110 Ti, 56 in hand) walked east toward a sentinel tile, then left to heal; the core died at r848
        if self.adjacent(here, t) and not healed:
            if self.hit_turret(ct, t) or not strict or ti >= 2:
                return (t, J_DEF)
            return False
        # the counter-sentinel is waited for (in place, for its titanium) only while the core is not being shot: local
        # fano B vs v75 seed 1 r88-104, the guard and the siege builder stood 16 rounds at their counter-sentinel tiles
        # 1-2 steps from two sentinels on our core with 48-72 Ti and 280 ammo, the core 284 -> 88, dead at r115
        if (not strict and not self.heal_need) or ti >= ct.get_sentinel_cost() or self.gun_ok(ct, ti):
            cs = self.counter_sentinel(ct, r, t)
            if cs:
                return cs
        if self.adjacent(here, t):
            if strict:
                return False                  # healed and no spike in hand: heal the core meanwhile
            saving = ct.get_global_ammo() >= 30 and ti < ct.get_sentinel_cost() + 20
            if healed and nspk >= 1:
                return False                  # the spikes do it; this builder goes back to work
            if not saving and not healed and self.hit_turret(ct, t):
                return (t, J_DEF)
            if healed and ti < ct.get_spike_cost():
                return False
            return (t, J_DEF)
        # strict: walk up only to hit an unhealed one with the Ti for 5 hits on arrival (server v118 Fable fano
        # r275-299: two builders walked to sentinels with 10-50 Ti and a spike unaffordable, 0 hits, 0 heals), a few
        # steps over the straight distance (local fano B v75 r105-141: the builder reached a hit only at r136); no
        # way to hit is not "no way to it" (the 30-round kill ban also stopped the spike once paid: local fano B v75
        # (8,15) r90, the healer's hit walk failed, its heals then spent the stock the spike waited for)
        if strict:
            if healed or ti < 10 or self.ban.get(("hit", t), -1) > r:
                return False
            self.detour_cap, self.far = 4, False
            ok = self.go(ct, self.stand_tiles(t))
            self.detour_cap = None
            if ok:
                return (t, J_DEF)
            self.ban[("hit", t)] = r + 15
            return False
        # a turret on our core that no walk reaches is reached by launcher hops (hop.route): local b214 B vs v75 (x,
        # d7fdb6e), sentinels (9,3)/(9,2) in a walled pocket 3 tiles from our core shot it from r309 to its death at
        # r512 while our 8 builders held 1,700+ Ti and pulsed (DEF.noway every 30 rounds)
        hop_ti = 0
        if self.hits_core(t, m.bk[t]) and ti >= ct.get_launcher_cost() + ct.get_spike_cost():
            hop_ti = ti - ct.get_spike_cost()
        if self.go(ct, self.stand_tiles(t), hop_ti=hop_ti):
            return (t, J_DEF)
        # no way to it from here: s_healcore stops sending this builder to it for 30 rounds (server v119 Fable dovre
        # r883-978: four builders walled in by the core, 1,288+ Ti, sent to kill two sentinels they could not reach,
        # 0 heals, the core died to 28 shots)
        if self.ban.get(("kill", t), -1) <= r:
            self.mark(ct, "DEF.noway", m.xy(t))
        self.ban[("kill", t)] = r + 30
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
        healers = [i for i in m.ebot if m.man(i, e) == 1]
        # a hit piece of ours that dies on the next strike unless healed, and that the heals still fitting before that
        # strike keep alive, beside this builder or one step off, is healed before the side spike when the heal cannot
        # wait a turn (heal_piece near: the window is computed from the strike timing, not fixed HP): the harvester
        # dies on the third hit (9 rounds), the side spike takes 13+ to kill. Above 12 HP the side spike goes first
        held = self.heal_piece(ct, e, near=True)
        if held:
            return held
        # one spike of ours deals 12 every 4 rounds (3 a round) and one enemy healer gives 4 a round (1 Ti a heal,
        # docs/florent-docs.md 1708, 1430): a healed enemy spike outlives one side spike, so a second goes beside it.
        # Top teams' server games on fano (scratchpad knife/duel.txt): one side spike kills 55-80% of enemy spikes,
        # median 25-49 rounds; two or more kill 93-100%, median 9-16 rounds; v16 put a second one 1 time in 38.
        if ours and (len(ours) >= 2 or not healers):
            return self.tend_spike(ct, e, ours[0]) or self.heal_piece(ct, e)
        # an enemy spike whose 8 tiles hold one of our core inlets (inlet: every line into that inlet dies, a conveyor
        # is 2 strikes; docs/florent-docs.md 1125, 1370) with no spike of ours beside it is paid past the zero-income
        # hold (reserve econ=True), unless a turret hits our core (alarm 100 goes first). v150-v153 server games vs the
        # top 5 (experiments/2026-12-04-ideas batch3 3): such a spike standing 300+ rounds in 22 of 46 losses, 0 of 38
        # wins; the hold kept a harvester's price over the spike's while nothing fed the core (batch2 H6)
        ring = not ours and self.alarm < 100 and any(self.inlet(j) for j in m.nb8(e))
        hs = self.hold(ct, r) if ring else 0
        afford = ct.get_global_resources() >= ct.get_spike_cost() + self.reserve(ct, r, spike=True, econ=ring)
        # a stand inside an enemy spike's reach is taken only when no safe one exists, the titanium is there now (the
        # builder builds on arrival and leaves) and it can take two hits (12 each, 40 HP: docs/florent-docs.md 1703).
        # Server v116: 45% of 716 enemy spikes by our pieces got a spike of ours beside them (top teams 81% of 249),
        # 471 of the 565 others while we could pay one; top teams build 117 of 493 side spikes from inside an enemy
        # spike's reach, v116 10 of 492 (scratchpad netspk2.py, 2026-12-03).
        risky_ok = afford and ct.get_hp() >= 28
        best, bscore, bstand, risky = None, None, None, False
        # a lost line tile beside the enemy spike is a site too (line=False): the enemy spike is what keeps that line
        # dead, and repair clears our spike off the tile once no enemy spike reaches it (econ.s_repair). v75 local 62
        # games: 2629 builder rounds with titanium and no site, 1813 of them with a lost line tile free beside the
        # enemy spike (2026-12-03, debug marks).
        # A side tile splits our walks only through tiles no builder walks while enemy spikes stand (their reach):
        # in 1-wide corridors every side tile was refused as a cut. Local v75 tjorn seed 1 (this code with a mark on
        # this branch): 667 rounds with titanium (192-1,406 against a 97-111 price) and no site, the side tiles refused
        # 2,019 times as cuts, 1,211 as occupied, 150 for no stand; enemy spikes (6,13) and (10,17) two and six tiles
        # from our core lived 130 and 800+ rounds. Server v130/v133 vs top 5: 90 of 149 enemy spikes on our core
        # inlets (born before r400) got their side spike after 10+ rounds or never, while a builder of ours had come
        # within 2 tiles in 84 of them (median 7 rounds after the spike: scratchpad agB/inlet.py). Our spike left
        # cutting a walk once nothing enemy is in its reach is taken down (unblock).
        reach = set()
        for j, (k, _) in m.eturret.items():
            if k == K_SPIKE:
                reach.add(j)
                reach.update(m.nb8(j))
        for s in m.nb8(e):
            if not m.buildable(s) or s in m.ebot or s in m.obot or self.cuts(s, line=False, blocked=reach):
                continue
            if m.env[s] in (E_TI, E_VOLT):
                continue
            stands = self.stand_tiles(s, away_from=e)
            stands = {v for v in stands if not any(m.cheb(v, j) <= 1 for j in m.eturret if m.eturret[j][0] == K_SPIKE)}
            rk = not stands
            if rk and risky_ok:
                stands = {v for v in self.stand_tiles(s, danger_ok=True) if v not in m.ebot}
            # a builder already orthogonally beside a side tile builds there now, inside the reach or not, when the
            # titanium is there and it can take two hits (risky_ok): it leaves on the next round (s_safety), and a walk
            # out to a safe stand and back costs 2+ rounds of a harvester that dies on the third hit (9 rounds)
            if risky_ok and m.man(here, s) == 1:
                stands = stands | {here}
                rk = False
            if not stands:
                continue
            hit_h = sum(1 for h in healers if m.cheb(s, h) <= 1)
            dist = min(m.man(here, v) for v in stands)
            sc = (rk, -hit_h, dist)
            if bscore is None or sc < bscore:
                best, bscore, bstand, risky = s, sc, stands, rk
        if best is None or not afford:
            if ours:
                return self.tend_spike(ct, e, ours[0]) or self.heal_piece(ct, e)
            # no titanium for the side spike yet (or no site): a heal (1 Ti) still holds the harvester it is killing.
            # A builder that would only wait walks up to 3 steps to a harvester's stand: below the spike's price it
            # cannot build a harvester either (both 20 x scale, docs/florent-docs.md 1388), and a chain keeps the
            # spike's price from its conveyors while this spike is unanswered and a line feeds the core (econ chain
            # keep, reserve with spike_need), so it waits by its ore or its next conveyor. Server v140 Merch hallands
            # B: spike (26,20) on our harvester (25,21) from r42, our builders stood beside ores (21,21) and (25,17)
            # r40-r47 with 10-33 Ti (both prices 48), the one at (22,21) two steps from the safe stand (24,21); the
            # harvester died on the third hit at r51, our side spike went up at r51. Server
            # v133-v140 vs the top teams (245 games): 1,188 of 1,224 harvesters beside a new enemy spike died, a median
            # 9 rounds after it (our side spike a median 18), none healed; a builder of ours stood 2-3 steps from a safe
            # stand in 149 of them, 1 or less in 124 (experiments/2026-12-04-idle/count.py)
            waits = not self.busy_chain() or (self.spike_need and (self.earning() or self.unseal))
            healed = self.heal_piece(ct, e, reach=3 if waits else 1)
            # ... and with a side site known, the builder that would only wait (no chain of its, or the spike hits one
            # of our core inlets: ring) waits on the site's safe stand, so the spike goes up the round the titanium is
            # there instead of a walk later (delay = max(walk, wait), not their sum). Local v75 4 games (integ2,
            # experiments/2026-12-04-dspeed): inlet spikes picked a median 8 rounds after they appear, our side spike a
            # median 26.5 rounds after the pick, the picker 3-10 steps off; hallands B: 267 DEF.noact on enemy spikes
            # with a median 13-29 Ti (the builder dropped the target after a strike cycle, picked another, walked back).
            # Stands here are safe ones only (risky_ok needs the titanium). No hop: lam 0, the hop's price is Ti.
            if healed or best is None or not (ring or not self.busy_chain()):
                return healed
            if here in bstand:
                return (e, J_DEF)
            if self.def_go(ct, bstand, "spike", 0, 0, avoid_danger=True):
                if self.ban.get(("prewalk", e), -1) <= m.round:
                    self.ban[("prewalk", e)] = m.round + SPIKE_STRIKE
                    self.mark(ct, "DEF.prewalk", m.xy(best), "vs", m.xy(e), "ti=%d" % ct.get_global_resources(),
                              "ring=%d" % ring)
                return (e, J_DEF)
            return False
        if here in bstand:
            p = m.pos(best)
            if m.bk[best] == K_MINE and m.bt[best] == T_OWN and ct.can_destroy(p):
                ct.destroy(p)
            if ct.can_build_spike(p):
                ti0 = ct.get_global_resources()
                ct.build_spike(p)
                self.mark(ct, "DEF.side_spike", m.xy(best), "vs", m.xy(e), "healers_hit=%d" % (-bscore[1]),
                          "risky=%d" % risky)
                if ring:
                    self.mark(ct, "DEF.ringspike", m.xy(best), "vs", m.xy(e), "ti=%d" % ti0, "hold_skipped=%d" % hs)
                log.dot(ct, p, (255, 0, 255))
            return (e, J_DEF)        # wait for titanium where we stand
        if self.def_go(ct, bstand, "spike", self.cut_rate(e), ct.get_spike_cost(), avoid_danger=not risky):
            return (e, J_DEF)
        return False

    def unblock(self, ct):
        """Our spike orthogonally next to this builder that splits our walks (cuts) with no enemy building or bot in its
        reach and no enemy spike within 2: destroyed (free, no cooldown: docs/florent-docs.md 1040), which also takes
        its +10% off the cost scale. act_spike builds side spikes on corridor tiles an enemy spike's reach already
        closes; this opens the corridor again once that spike is gone."""
        m = self.mem
        here = self.me(ct)
        for v, d in m.nb4(here):
            if not (m.bk[v] == K_SPIKE and m.bt[v] == T_OWN):
                continue
            if any((m.bt[j] == T_ENEMY and m.bk[j] != K_NONE) or j in m.ebot for j in m.nb8(v)):
                continue
            if any(k == K_SPIKE and m.cheb(v, j) <= 2 for j, (k, _) in m.eturret.items()):
                continue
            if not self.cuts(v, line=False):
                continue
            p = m.pos(v)
            try:
                if ct.can_destroy(p):
                    ct.destroy(p)
                    self.mark(ct, "DEF.unblock", m.xy(v))
                    return
            except Exception:
                pass

    def tend_spike(self, ct, e, s):
        """Our side spike s against enemy spike e: heal it from outside e's reach while it is hurt."""
        m = self.mem
        here = self.me(ct)
        stand = self.stand_tiles(s, away_from=e)
        bid = m.bid.get(s)
        hurt = False
        try:
            hurt = bid is not None and ct.get_hp(bid) < ct.get_max_hp(bid)
        except Exception:
            hurt = False
        if not hurt:
            return False       # our spike is whole: work meanwhile, come back when it is hit (a heal is 4 HP, 1 Ti)
        # the strike race is ours without the heal: our spikes beside e kill it in ceil(he / (12 n)) strikes, the enemy
        # spikes beside s kill s in ceil(hs / (12 k)); both strike every SPIKE_FIRE_COOLDOWN rounds (12 each,
        # docs/florent-docs.md 1708). Two strikes ahead (one of slack for the reload timing) the builder leaves to
        # answer the next spike. Server v152 vs the top five (35 games, experiments/2026-12-04-defloop/tendneed.py):
        # 5,559 heals on our spikes beside an enemy spike, 1,089 with the race already two strikes ours, while 306 of
        # 604 enemy spikes that killed our pieces waited 10+ rounds unanswered with a spike's price in hand
        # (answerwait.py); local v75 aland A r105-r128: two of our four builders healed side spikes 20 rounds while
        # (8,3) (3 tiles from our core) waited 61 rounds for its answer
        try:
            hs = ct.get_hp(bid)
            he = self.SPK_HP
            ebid = m.bid.get(e)
            if ebid is not None and e in m.vis:
                he = ct.get_hp(ebid)
            n = sum(1 for q in m.nb8(e) if m.bk[q] == K_SPIKE and m.bt[q] == T_OWN)
            k = sum(1 for i, (kk, _) in m.eturret.items() if kk == K_SPIKE and m.cheb(i, s) <= 1)
            if n and k and -(-he // (self.SPK_DMG * n)) + 2 <= -(-hs // (self.SPK_DMG * k)):
                if self.ban.get(("tendskip", s), -1) <= m.round:
                    self.ban[("tendskip", s)] = m.round + 10
                    self.mark(ct, "DEF.tendskip", m.xy(s), "vs", m.xy(e), "hp=%d" % hs, "ehp=%d" % he,
                              "n=%d" % n, "k=%d" % k)
                return False
        except Exception:
            pass
        if self.spare(ct, m.round) < 1:
            return False       # the zero-income hold (hold): the harvester's price first
        dist = min([m.man(here, v) for v in stand] or [0])
        if not self.heal_pays(ct, s, ct.get_hp(bid), dist):
            self.noheal(ct, s, ct.get_hp(bid))
            return False       # it dies before our spikes kill theirs, heals or not (heal_pays)
        if here in stand:
            if ct.can_heal(m.pos(s)):
                ct.heal(m.pos(s))
                self.mark(ct, "DEF.heal", m.xy(s))
            return (e, J_DEF)
        if stand and self.go(ct, stand):
            return (e, J_DEF)
        return False

    # engine: a spike strikes all 8 neighbours for 12 every 4 rounds, a heal gives 4 (docs/florent-docs.md 1119, 1708,
    # 1028)
    SPK_DMG, SPK_RELOAD, HEAL_HP = 12, 4, 4

    def strike_turns(self, r, j, hp):
        """Our turns left before the next enemy spike strike on piece j, or None while unknown. A drop in its HP between
        two consecutive turns of ours puts a strike between them; the next one comes SPK_RELOAD rounds later, so
        SPK_RELOAD of our turns from that round, counted down with the reload period (kept for two periods)."""
        if not hasattr(self, "_pobs"):
            self._pobs = {}
        ob = self._pobs.get(j)
        sr = ob[2] if ob is not None else None
        if ob is None or ob[1] != r:
            if ob is not None and ob[1] == r - 1 and hp < ob[0]:
                sr = r
            self._pobs[j] = (hp, r, sr)
        if sr is None or r - sr >= 2 * self.SPK_RELOAD:
            return None
        return self.SPK_RELOAD - (r - sr) % self.SPK_RELOAD

    SPK_HP = GameConstants.SPIKE_MAX_HP

    def heal_pays(self, ct, j, hp, dist=0, answer=False):
        """Heals on our piece j (HP hp, a stand dist steps away) beside enemy spikes outlast them: the HP plus the heals
        we can afford by the time our answer has killed every enemy spike beside j is above the damage those spikes do
        to j meanwhile. Engine: a spike strikes all 8 neighbours for SPIKE_DAMAGE 12 every SPIKE_FIRE_COOLDOWN 4 rounds,
        a heal gives HEAL_AMOUNT 4 for 1 Ti, one a round per builder (docs/florent-docs.md 1119, 1708, 1028). Our
        answer to enemy spike e: our spikes beside it, 12 every 4 each, on its HP (in sight, else SPIKE_MAX_HP 40); with
        none, the spike this builder lays (answer: act_spike, dist + 1 rounds away) or one paid from income once the
        stock reaches its price plus the reserve (ledger.our_income). Heals are paid from the stock plus income over
        that time less that spike's price and the zero-income hold. No heal when the piece dies anyway: server v148
        tiebreak losses healed conveyors / spikes beside enemy spikes 330-512 times a game while the passive income was
        all we had (experiments/2026-12-04-v148econ/heals.txt)."""
        m = self.mem
        spk = [i for i, (k, _) in m.eturret.items() if k == K_SPIKE and m.cheb(i, j) <= 1]
        if not spk:
            return True
        r = m.round
        ti = ct.get_global_resources()
        inc = max(0.1, ledger.our_income(m))
        T, price = 0, 0
        for e in spk:
            ours = sum(1 for q in m.nb8(e) if m.bk[q] == K_SPIKE and m.bt[q] == T_OWN)
            arr = 0
            if ours == 0:
                need = ct.get_spike_cost() + self.reserve(ct, r, spike=True)
                arr = dist + 1 if answer and ti >= need else int(-(-max(0, need - ti) // inc)) + dist + 1
                price += ct.get_spike_cost()
                ours = 1
            ehp = self.SPK_HP
            bid = m.bid.get(e)
            if bid is not None and e in m.vis:
                try:
                    ehp = ct.get_hp(bid)
                except Exception:
                    pass
            # strikes our spikes need, each SPK_RELOAD rounds apart (the first may be a full reload away)
            T = max(T, arr + self.SPK_RELOAD * -(-ehp // (self.SPK_DMG * ours)))
        dmg = self.SPK_DMG * len(spk) * -(-T // self.SPK_RELOAD)
        budget = ti + inc * T - price - self.hold(ct, r)
        n = max(0, min(T - dist, int(budget)))
        return hp + self.HEAL_HP * n > dmg

    def noheal(self, ct, j, hp):
        """DEF.noheal once per 20 rounds per piece: a heal refused by heal_pays."""
        m = self.mem
        if self.ban.get(("noheal", j), -1) <= m.round:
            self.ban[("noheal", j)] = m.round + 20
            self.mark(ct, "DEF.noheal", m.xy(j), "k=%d" % m.bk[j], "hp=%d" % hp)

    def heal_now(self, m, j, hp, left, dist):
        """Heal piece j now, before the side spike (heal_piece near). The fixed 9-16 HP window it replaces was never
        reached by an unhealed piece: 12 a strike takes a harvester 30 -> 18 -> 6 and a conveyor 20 -> 8 (server v140
        top five, no piece heals: after 12-damage hits beside an enemy spike our harvesters stood at 18 200 times, 6
        198, 16 4, conveyors at 8 1,106; v141 22 of 658 harvester hits in 9-16, after heals; experiments/2026-12-04-
        thresholds/pieceheal.py), and 13-16 outlasts the next strike unhealed. Engine condition: the
        piece dies on the next strike (hp <= its damage, every known enemy spike beside it), the heals that fit before
        it save it (hp + 4 n > damage, n = turns left minus steps to a stand), and a turn given to the side spike first
        would leave too few (hp + 4 (n - 1) <= damage). Strike timing unknown: this turn's heal only (n = 1 - steps)."""
        dmg = self.SPK_DMG * max(1, sum(1 for i, (k, _) in m.eturret.items() if k == K_SPIKE and m.cheb(i, j) <= 1))
        n = (1 if left is None else left) - dist
        return hp <= dmg and hp + self.HEAL_HP * n > dmg and hp + self.HEAL_HP * (n - 1) <= dmg

    def heal_piece(self, ct, e, near=False, reach=1):
        """A hurt harvester (or line conveyor / splitter) of ours in enemy spike e's reach, healed from an orthogonal
        tile outside every known enemy spike's reach. The spike hits 12 every 4 rounds (3 a round) and a heal gives 4
        for 1 Ti (docs/florent-docs.md 1119, 1430), so one builder healing holds a 30-HP harvester (it dies on the third
        hit, 9 rounds, unhealed) while it still gives 10 Ti every 4 rounds (2.5 a round for 1 a round; doc 1219).
        Nothing healed our harvesters before: server v137 vs Fable Maximus (6 of 7 lost), 56 of our 120 harvesters
        died beside an enemy spike, a median 9 rounds after it was built (three hits), with 0 heals on them (hallands A
        17 of 20; aland A 9 died r196-279 after our 2,140 collected by r200 had led their 1,540). Fable healed its own
        harvesters 170 times (lofoten, aland) and lost 13 of 50 beside our spikes in lofoten / aland / hallands
        (experiments/2026-12-04-fablepup/hcount.py). near: before the side spike, only a piece heal_now passes, from a
        stand at most one step away. Too few heals before the next strike do not save it (local fb137 samso A, first
        try: a heal at 6 HP at r18 instead of the side spike, the harvester died at r20, rebuilt r63 against r36
        without it); above 12 it outlasts the next hit unhealed, and heals there kept the builder from the side spike for good (4 a
        round against 3 keeps the piece just under full: second try, 23 heals on (7,9) r13-38, 100 Ti collected at
        r100 against 690). Otherwise act_spike calls it when it has nothing else to do for e, again only from a stand
        at most one step away: walks to farther stands made 0-heal games differ (fb137 samso A, 0 heals, 1,930 Ti at
        r200 against 2,120; tjorn A 290 against 480). reach: up to that many steps to a harvester's stand (act_spike,
        for a builder with no titanium for the side spike that would otherwise wait); line pieces stay at one."""
        m = self.mem
        if ct.get_global_resources() < 1:
            return False
        here = self.me(ct)
        best, bkey, bstand = None, None, None
        for j in m.nb8(e):
            if m.bt[j] != T_OWN or m.bk[j] not in (K_HARV, K_CONV, K_SPLIT):
                continue
            if m.bk[j] != K_HARV and j not in m.net:
                continue
            if m.bk[j] != K_HARV and not self.carried(j):
                self.dead_mark(ct, j)
                continue          # a line piece with no standing harvester upstream carries nothing (econ.carried)
            bid = m.bid.get(j)
            try:
                hp, mx = ct.get_hp(bid), ct.get_max_hp(bid)
            except Exception:
                continue
            left = self.strike_turns(m.round, j, hp) if near else None
            if hp >= mx:
                continue
            stand = self.stand_tiles(j)
            if not stand:
                continue
            dist = min(m.man(here, v) for v in stand)
            if near and not self.heal_now(m, j, hp, left, dist):
                continue
            if dist > (reach if m.bk[j] == K_HARV else 1):
                continue      # a walk to it took the builder off its work for heals that came too late (below)
            if not self.heal_pays(ct, j, hp, dist, answer=near):
                self.noheal(ct, j, hp)
                continue      # dies before our answer kills the spike, heals or not (heal_pays)
            key = (m.bk[j] != K_HARV, hp, dist)
            if bkey is None or key < bkey:
                best, bkey, bstand = j, key, stand
        if best is None:
            return False
        if here in bstand:
            p = m.pos(best)
            if ct.can_heal(p):
                ct.heal(p)
                self.mark(ct, "DEF.heal_piece", m.xy(best), "k=%d" % m.bk[best], "hp=%d" % bkey[1], "vs", m.xy(e),
                          "near=%d" % near)
            return (e, J_DEF)
        if self.go(ct, bstand):
            return (e, J_DEF)
        return False

    def dead_mark(self, ct, j):
        """ECON.deadline once per 50 rounds per tile: line work refused on j (econ.carried)."""
        m = self.mem
        if self.ban.get(("dead", j), -1) <= m.round:
            self.ban[("dead", j)] = m.round + 50
            self.mark(ct, "ECON.deadline", "heal", m.xy(j))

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
        # a spiker (threat_list) gets the spike once it has held one tile 2 rounds (it builds from there; server v153
        # Coreflood hallands: one stood 4-13 rounds per spot, 74 of 230 rounds): before that our builder follows it to
        # a stand and waits, so the spike's 20 Ti and +10% price (docs/florent-docs.md 1334) are not left behind it
        sp = getattr(self, "spk_t", {}).get(e)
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
            if sp is not None:
                # for a spiker the tile that also reaches enemy spikes first: one spike hits all 8 tiles round it
                # (R-SPK-03, spike_beside), so it strikes the builder and the spike it stands by
                sc = (-sum(1 for j in m.nb8(s) if m.bk[j] == K_SPIKE and m.bt[j] == T_ENEMY), sc)
            if bsc is None or sc < bsc:
                best_s, bsc, bst = s, sc, stands
        if best_s is None:
            return False
        if here in bst:
            if sp is not None and r - sp[3] < 2:
                return (e, J_DEF)
            p = m.pos(best_s)
            if m.bk[best_s] == K_MINE and m.bt[best_s] == T_OWN and ct.can_destroy(p):
                ct.destroy(p)
            # a spiker standing 2+ rounds within 4 of our lines (threat_list) is paid past the zero-income hold
            # (reserve econ=True): it is what keeps the income at zero. Server v153 Coreflood hallands, the frozen
            # stretch r200-r900: Ti 10-33 against a spike plus a harvester's price (experiments/2026-12-04-ideas
            # batch2 H1/H6); the hold kept the answer back while the passive income went to lines the spikes killed
            hs = self.hold(ct, r) if sp is not None else 0
            need = ct.get_spike_cost() + self.reserve(ct, r, spike=True, econ=sp is not None)
            if ct.get_global_resources() >= need and ct.can_build_spike(p):
                ct.build_spike(p)
                self.mark(ct, "DEF.bot_spike", m.xy(best_s), "vs", m.xy(e), "spiker=%d" % (sp is not None),
                          "hold_skipped=%d" % hs)
                log.dot(ct, p, (255, 128, 0))
                return (e, J_DEF)
            if sp is not None and self.ban.get(("spkw", e), -1) <= r:
                self.ban[("spkw", e)] = r + 25
                self.mark(ct, "DEF.spiker_wait", m.xy(e), "ti=%d" % ct.get_global_resources(), "need=%d" % need)
            return False
        if self.go(ct, bst):
            return (e, J_DEF)
        return False

    def act_site(self, ct, r, e):
        """Enemy builder walking up to an open sentinel site of our core (sent_sites): our spike on a tile beside it
        (Chebyshev 1: 12 to it every 4 rounds, docs/florent-docs.md 1121), the tile covering the most of those sites
        (the site itself, which it denies, or one of its 8 neighbours, so a sentinel built there and the healer on its
        stand are in reach), then the shortest walk. The spike is the one act_turret builds beside the sentinel once it
        stands; built now it is the same price, and the sentinel's 18 every 2 rounds on the core (docs 1092) while our
        builder walks up and the spike's 4 strikes clear its 40 HP are not taken. Price as that spike's in act_turret:
        the stock less the zero-income hold (spare). The counter-sentinel reserve is not kept from it: that reserve
        is there for the sentinel this spike stops from standing (local aland A vs v75: Ti 72-122 r418-424 against a
        spike + reserve over that while the builders of four sentinels on our core walked in)."""
        m = self.mem
        here = self.me(ct)
        if any(m.bk[j] == K_SPIKE and m.bt[j] == T_OWN for j in m.nb8(e)):
            return False
        sites = self.sent_sites(e)
        if not sites:
            return False
        if self.spare(ct, r) < ct.get_spike_cost():
            return False
        best, bsc, bst, bcov = None, None, None, 0
        for s in m.nb8(e):
            if not m.buildable(s) or s in m.ebot or s in m.obot or s == here or m.env[s] in (E_TI, E_VOLT):
                continue
            if self.cuts(s) or self.inlet(s):
                continue
            stands = self.stand_tiles(s)
            if not stands:
                continue
            cov = sum(1 for x in sites if x == s or m.cheb(x, s) == 1)
            if not cov:
                continue
            dist = min(m.man(here, v) for v in stands)
            sc = (-cov, dist, m.ck(s))
            if bsc is None or sc < bsc:
                best, bsc, bst, bcov = s, sc, stands, cov
        if best is None or bsc[1] > 12:       # spike_beside's walk limit
            return False
        if here in bst:
            p = m.pos(best)
            if m.bk[best] == K_MINE and m.bt[best] == T_OWN and ct.can_destroy(p):
                ct.destroy(p)
            if ct.can_build_spike(p):
                ct.build_spike(p)
                self.mark(ct, "DEF.sentsite", m.xy(best), "vs", m.xy(e), "cover=%d" % bcov, "sites=%d" % len(sites))
                log.dot(ct, p, (255, 0, 255))
                return (e, J_DEF)
            return False
        if self.go(ct, bst):
            return (e, J_DEF)
        return False

    GUN_AMMO = 28          # 7 gunner shots of 4: 49 damage, a sentinel's 40 HP unhealed

    def gun_ok(self, ct, ti):
        """A gunner of ours is in reach of the purse: ammo for a kill and the gunner's price (base 20, a spike's)."""
        return ct.get_global_ammo() >= self.GUN_AMMO and ti >= ct.get_gunner_cost()

    def counter_sentinel(self, ct, r, t, gun_only=False):
        """An enemy sentinel / gunner by our pieces with our ammo in hand: our own sentinel on a tile whose line reaches
        it (5 straight, 4 diagonal: R-TUR-02; the line is not blocked: R-SEN-03), facing it. Once per target.
        Short of the sentinel's price (30 base) but with the gunner's (20 base, the same as a spike) and its ammo: our
        gunner (7 a round, docs/florent-docs.md 1078) on a line 3 straight / 2 diagonal (radius^2 13) with nothing
        between (walls, buildings and bots stop it), off the enemy turret's own line to our core (25 HP). A gunner
        out-damages a healer (4 a heal) where a spike (12 every 4) does not, and it uses the ammo that otherwise lies
        idle: server v141 vs TF A, our ammo 260-2,830 while sentinels shot our core in dovre, lofoten, samso and tjorn,
        Ti under the sentinel price (100-115) in all of those rounds and under the spike's (63-97) in 70-95%; the
        healed sentinels lived beside our spikes (dovre (4,5) 2 spikes, 21 TF heals; hallands (6,1) 21 heals)."""
        m = self.mem
        if m.bk[t] not in (K_SENT, K_GUN) or ct.get_global_ammo() < COUNTER_AMMO:
            return False
        # one of ours already aims at it?
        if self.ban.get(("cs", t), -1) > r:
            return False
        tx, ty = m.xy(t)
        # ... or one of our sentinels / gunners stands on a line in reach of it (the ban above is this builder's
        # alone: local v16 vs puppet tf141_dovre_A r160-161, our sentinel (4,5) then our gunner (7,3) on the same
        # enemy sentinel (7,2) in two rounds by two builders, Ti 195 -> 23)
        for (dx, dy) in D8:
            for n in range(1, (4 if dx and dy else 5) + 1):
                sx, sy = tx - dx * n, ty - dy * n
                if not m.inb(sx, sy):
                    break
                s = m.idx(sx, sy)
                if m.bt[s] == T_OWN and (m.bk[s] == K_SENT or m.bk[s] == K_GUN and n <= (2 if dx and dy else 3)):
                    return False
        ti = ct.get_global_resources()
        gun = gun_only or (ti < ct.get_sentinel_cost() and self.gun_ok(ct, ti))
        # the kind picked in the last two rounds holds while the purse still pays it: a stock crossing the sentinel
        # price on the walk turned a gunner walk into a sentinel walk to another tile (local senja B vs v75 seed 1 r186)
        pk = getattr(self, "picks", {}).get(("cs", t))
        if pk is not None and r - pk[1] <= 2 and pk[2] and not gun and self.gun_ok(ct, ti):
            gun = True
        here = self.me(ct)
        field = self.walk_field(here)
        ray = set()                           # the enemy turret's directions that reach a core tile of ours
        if gun and m.core is not None:
            for c in m.core_tiles(m.core):
                cx, cy = m.xy(c)
                ddx, ddy = cx - tx, cy - ty
                if ddx == 0 or ddy == 0 or abs(ddx) == abs(ddy):
                    ray.add(((ddx > 0) - (ddx < 0), (ddy > 0) - (ddy < 0)))
        best, bsc, bstand, bdir = None, None, None, None
        cands = {}
        # One counter on a line through several enemy turrets aimed at our core kills them one after another: a
        # sentinel's line is never blocked (docs/florent-docs.md 1092) and reaches 5 straight / 4 diagonal (r^2 32), a
        # gunner's stops at the first target and reaches 3 / 2 (r^2 13), the next one in line is shot once the first
        # dies. Local v16 vs v75 (bank/dev 698 games): in the 176 attacked losses 5.1 enemy sentinels shot our core and
        # one tile's line held 2.3 of them on average (experiments/2026-12-11-exp-a). Each turret more on the line is
        # worth `ext` steps of walk: a counter saved is its price in Ti, i.e. HEAL_AMOUNT 4 HP of core heal per Ti,
        # against a step's delay costing SENTINEL_DAMAGE / SENTINEL_FIRE_COOLDOWN = 9 HP a round per enemy turret on
        # our core: ext = 4 * price / (9 * aimed).
        aimed = {i for i, (kk, rr) in m.eturret.items() if kk in (K_SENT, K_GUN) and m.bt[i] == T_ENEMY
                 and r - rr <= 5 and self.hits_core(i, kk)}
        price = ct.get_gunner_cost() if gun else ct.get_sentinel_cost()
        ext = GameConstants.HEAL_AMOUNT * price / float(
            GameConstants.SENTINEL_DAMAGE // GameConstants.SENTINEL_FIRE_COOLDOWN * max(1, len(aimed)))

        def cover(sx, sy, dx, dy):
            n = 0
            for j in range(1, (2 if dx and dy else 3) + 1 if gun else (4 if dx and dy else 5) + 1):
                if not m.inb(sx + dx * j, sy + dy * j):
                    break
                q = m.idx(sx + dx * j, sy + dy * j)
                if q in aimed or q == t:
                    n += 1
                elif gun and (m.env[q] in (E_WALL, E_UNK) or m.bk[q] != K_NONE):
                    break
            return max(1, n)
        for k, (dx, dy) in sorted(enumerate(D8), key=lambda kd: m.d8.index(kd[1])):   # seat-frame order
            if gun:
                reach = 2 if dx and dy else 3
                if (-dx, -dy) in ray:
                    continue
            else:
                reach = 4 if dx and dy else 5
            for n in range(1, reach + 1):
                sx, sy = tx - dx * n, ty - dy * n
                if not m.inb(sx, sy):
                    break
                s = m.idx(sx, sy)
                q = None
                if gun and n > 1:
                    q = m.idx(tx - dx * (n - 1), ty - dy * (n - 1))     # the tile the shot crosses last
                    # our own body on q moves off (it is the builder that walks here): counting it as a block made the
                    # gunner tile flip each step and the builder circle (local senja B vs v75 r173-r193, (11..14,18..19)
                    # around a healed sentinel (14,17), 0 gunners, core 464 -> 0 with 1,240 ammo and 140-285 Ti)
                    if m.env[q] in (E_WALL, E_UNK) or m.bk[q] != K_NONE or q in m.ebot or (q in m.obot and q != here):
                        break
                if not m.buildable(s) or s in m.ebot or s in m.obot or s in self.danger or self.cuts(s):
                    continue
                if m.env[s] in (E_TI, E_VOLT):
                    continue
                stands = {v for v in self.stand_tiles(s) if v != q}      # not standing in its own line of fire
                if not stands:
                    continue
                # walked steps, not Manhattan: round our own spikes by the turret the Manhattan-nearest site flipped
                # with each step (local senja B vs v75 seed 1 r183-r185, gunner site (14,16) / (13,16) by turns)
                dist = min(field.get(v, 99) for v in stands)
                if dist > (8 if gun else 16):
                    continue
                cov = cover(sx, sy, dx, dy)
                sc = dist - ext * (cov - 1)
                if s not in cands or sc < cands[s][0]:
                    cands[s] = (sc, stands, DIR8[k], cov, dist)
                if bsc is None or sc < bsc:
                    best, bsc, bstand, bdir = s, sc, stands, DIR8[k]
        keep = self.keep_pick(("cs", t), r, {s: v[0] for s, v in cands.items()})
        if keep is not None:
            best, (bsc, bstand, bdir, _, _) = keep, cands[keep]
        if best is None:
            return False
        bcov = cands[best][3]
        self.picks[("cs", t)] = (best, r, gun)
        if here in bstand:
            p = m.pos(best)
            # our own mine on the site goes first (destroy is free, docs/florent-docs.md 1040; mem.buildable counts it
            # free): local senja B vs v75 seed 1 r188-r196, our builder stood at (14,22) by its sentinel site (15,22)
            # holding our mine, can_build False each round with 267 Ti and 1,550 ammo, "waiting for the titanium"
            if m.bk[best] == K_MINE and m.bt[best] == T_OWN and ct.can_destroy(p):
                ct.destroy(p)
            if gun:
                if ct.can_build_gunner(p, bdir):
                    ct.build_gunner(p, bdir)
                    self.ban[("cs", t)] = r + 20
                    self.mark(ct, "HIT.gunner", m.xy(best), "vs", m.xy(t), "cov=%d" % bcov)
                    log.dot(ct, p, (255, 128, 0))
                    return (t, J_DEF)
                return False
            if ct.can_build_sentinel(p, bdir):
                ct.build_sentinel(p, bdir)
                self.ban[("cs", t)] = r + 40
                self.mark(ct, "HIT.sentinel", m.xy(best), "vs", m.xy(t), "cov=%d" % bcov)
                log.dot(ct, p, (128, 0, 255))
                return (t, J_DEF)
            return (t, J_DEF)          # in place: wait for the titanium
        if self.go(ct, bstand):
            return (t, J_DEF)
        return False

    def guard(self):
        return self.idx is not None and self.idx % 4 == 3

    def s_holes(self, ct, r):
        # not while stock is being pulsed nor from r600: our home mines laid from r150 in the 70 server v130/v133 games
        # vs the top 5 were 531 mines, 10,877 Ti and 3 enemy builders killed (192 / 4,259 Ti / 1 from r600); in the
        # losses s_holes was 7,649 Ti, the largest mine share, and its gate (Ti >= cost + 300) took the pulse stock
        # (experiments/2026-12-04-v16-prune/minecat.out, scratchpad agC/losses.md 4)
        if self.phase == OPEN or r < 150 or r >= 600 or self.pulse_need:
            return False
        return self.holes(ct, r)

    def s_ring(self, ct, r):
        """Before r150 the guard lays mines on the walking ring 2-6 tiles out from our core, ahead of the economy.
        Top teams' server games (162 matches 2026-12-03, experiments/2026-12-03-v16/mine_use.py): 1.9-2.9 mines by
        r30 and 3.8-8.1 by r100, median Chebyshev 3-5 from their core, 0.6-1.2 enemy builders killed by mines a game;
        v16: 0.1 by r30, median 14 tiles out, 0.18 kills. On sognefjord the enemy walks up and spikes the core entrance
        from r9-r19 (Merch, TF, Pantheon); Fable and Merch at home mine that ring from r8 and are not spiked. A mine
        is 6 Ti, hidden, and kills the first enemy builder on it (docs/florent-docs.md 1270-1290)."""
        if r >= 150 or not self.contact or not self.guard() or self.busy_chain():
            # only once an enemy has been at our home (core stance contact): laid from the start on every map the
            # guard's lost economy cost 13,990 -> 13,377 Ti a game on the 90 local games (gotland r30: 6 -> 3
            # harvesters); a chain half laid is finished first
            return False
        return self.holes(ct, r, early=True)

    def holes(self, ct, r, early=False):
        m = self.mem
        if m.core is None:
            return False
        cost = ct.get_mine_cost()
        keep = 0 if early else 300
        if not early and not self.race():
            # the stock the core keeps from pulsing (core.py "pulse": a counter-sentinel, a spike and one healer at
            # today's prices) is not laid as mines either, or the stock pulsing no longer takes goes here instead
            keep = max(keep, ct.get_sentinel_cost() + ct.get_spike_cost() + ct.get_builder_bot_cost() + 150)
        if ct.get_global_resources() < cost + max(keep, self.reserve(ct, r)):
            return False
        if early:
            cap = 3 if r < 60 else 6
            n = 0
            for i in range(m.N):
                if m.bk[i] == K_MINE and m.bt[i] == T_OWN and m.core_cheb(i, m.core) <= 6:
                    n += 1
            if n >= cap:
                return False
        elif sum(1 for i in m.vis if m.bk[i] == K_MINE and m.bt[i] == T_OWN) >= 8:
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
        conn = m.connected()
        anchors = [h for h in m.order(m.harv) if h not in m.broken and any(v in conn for v, d in m.nb4(h))
                   and m.core_cheb(h, m.core) <= 6]
        for a in anchors:
            for t in m.nb8(a):
                cands.append((t, 6))
        for t, w in cands:
            if t in seen:
                continue
            seen.add(t)
            if early and not 2 <= m.core_cheb(t, m.core) <= 6:
                continue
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
        # nor in front of a standing conveyor of ours (builder.feeds_into): a mine there ends that line
        return not self.feeds_into(t)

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
