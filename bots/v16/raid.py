"""Enemy-side domain of the v16 builder (RaidMixin): the sentinel siege of the enemy core and line raids.
Owned store use: claim job J_SIEGE, the SIEGE stance (core.py, threshold SIEGE_AMMO here). Builders: idx % 2 == 0
when the stance is SIEGE (siege_member), idx % 4 == 1 for the raider (switch). Order in the chain: s_siege, s_raid.
docs/build-v16-2026-12-02.md 7."""
from fcode import EntityType  # noqa: F401

import log  # noqa: F401
import nav  # noqa: F401
from const import *  # noqa: F401,F403

# the early rusher (raid change R1, 2026-12-02): opening builder number RAID_IDX walks to the enemy side at once and
# spikes beside the enemy's harvesters / lines, then stays by its spike healing it (TF's "sacrifice" post, user review
# 2026-12-02 00:2x). Earlier form (idx % 4 == 1, from r40 after contact): dev e28 13 against 19 games won.
RAID_ON = True
RAID_IDX = 2          # the second opening builder (the first one starts the economy)
RAID_END = 400        # no raid after this round (the siege stance takes the enemy side)
RAID_WALL = False     # R3 (off): barriers on free enemy-side ore beside the raider; dev pairs vs R1 +8 -13 (net -5)
RAID_WALL_MAX = 8
RAID_HEALERS = False
RAID_HEIR = False     # R4 (not yet measured): a builder born after the raider died (before RAID_HEIR_END) takes the raid and its claim slot
RAID_HEIR_END = 250
# R5: the siege and the raid spend above the defence share only (reserve(): one counter-sentinel). Defence finding on
# e41 (= R1): Ti / ammo ~0 when the first enemy sentinel reached our core line, b072 A seed 2: 9 siege sentinels ~900 Ti
# then 5 enemy sentinels in 20 rounds with our Ti ~60.
SIEGE_KEEP = True  # R2 (off): spots with enemy builders within 2 score lower; dev pairs vs R1 +6 -4 (net +2)


class RaidMixin:
    def raider(self):
        """The raider while its raid is open: opening builder RAID_IDX on a board without a pit (walking only), or the
        heir that took its claim slot after it died (raid_heir_check)."""
        if not RAID_ON or getattr(self, "raid_over", False) or self.mem.pit is not None:
            return False
        if self.idx == RAID_IDX:
            return True
        if RAID_HEIR and getattr(self, "raid_heir", None) is None:
            self.raid_heir = self.raid_heir_check()
        return bool(getattr(self, "raid_heir", False))

    def raid_can_pay(self, ct, r, cost):
        """Enemy-side spending leaves the defence share (reserve) in the stock (R5, SIEGE_KEEP)."""
        if not SIEGE_KEEP:
            return True
        return ct.get_global_resources() - cost >= self.reserve(ct, r)

    def raid_heir_check(self):
        """Once, in my first rounds of life: the raider's claim slot ((RAID_IDX - 1) % 8, written every turn by the living
        raider) has gone quiet, so the raider is dead; I take its raid and write my claims to its slot (the next new
        builder then sees it alive again). The core spawns at most one builder a round, so two heirs need two quiet
        reads two rounds apart."""
        ct = getattr(self, "_ct", None)
        if ct is None:
            return None
        r = ct.get_current_round()
        if self.idx is None or self.idx <= RAID_IDX or r >= RAID_HEIR_END or r - self.born > 2:
            return None if r - self.born <= 2 and r < RAID_HEIR_END else False
        if r - self.born < 1:
            return None
        k = (RAID_IDX - 1) % 8
        v = self.board.words[S_CLAIM0 + k]
        if not (v & 1):
            return False                      # never written: no raider yet
        a = (r - ((v >> 13) & 1023)) & 1023
        if a <= 3:
            return False
        self.slot = k
        self.mark(ct, "RAID.heir", "idx=%d" % self.idx, "quiet=%d" % a)
        return True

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

    def raid_wall(self, ct, r, ec, holding):
        """A barrier on a free ore tile beside the raider in the enemy half: the enemy loses that harvester site until
        builders dig 30 HP out (2 Ti for 2: 30 Ti, 15 actions). TF walls the ore near its own side and spikes the ore
        toward ours (user review 2026-12-02 00:2x). Only when the titanium for the next spike stays in the stock, or
        while the spike is already up."""
        m = self.mem
        n = getattr(self, "raid_walls", 0)
        if n >= RAID_WALL_MAX or not ct.can_act():
            return False
        bc = ct.get_barrier_cost()
        keep = self.reserve(ct, r) + (0 if holding else ct.get_spike_cost())
        if ct.get_global_resources() < bc + keep:
            return False
        here = self.me(ct)
        for v, d in m.nb4(here):
            if m.env[v] not in (E_TI, E_VOLT) or not m.buildable(v) or v in m.ebot or v in m.obot:
                continue
            if m.bk[v] != K_NONE:
                continue
            if m.core_d2(v, ec) >= m.core_d2(v, m.core) or self.cuts(v):
                continue
            p = m.pos(v)
            if ct.can_build_barrier(p):
                ct.build_barrier(p)
                self.raid_walls = n + 1
                self.mark(ct, "RAID.wall", m.xy(v), "n=%d" % (n + 1))
                return True
        return False

    def s_raid(self, ct, r):
        """The rusher: (1) hold by our raid spike and heal it while it has prey, (2) walk to the best spike spot by the
        enemy's harvesters and lines and build there, (3) with none known walk the ring around the enemy core."""
        if not self.raider():
            return False
        m = self.mem
        if m.core is None:
            return False
        if r >= RAID_END:
            self.raid_over = True
            self.mark(ct, "RAID.end", "round")
            return False
        here = self.me(ct)
        ec = m.enemy_core_guess()
        if ec is None:
            return False
        rj = getattr(self, "rj", None)
        if RAID_WALL and self.raid_wall(ct, r, ec, rj is not None and rj["s"] == "hold"):
            return (here, J_SIEGE)
        # 1 hold: stand by our spike and heal it while it still has prey
        if rj is not None and rj["s"] == "hold":
            t = rj["t"]
            gone = t in m.vis and not (m.bt[t] == T_OWN and m.bk[t] == K_SPIKE)
            if gone:
                self.mark(ct, "RAID.lost", m.xy(t), "held=%d" % (r - rj["t0"]))
                rj = self.rj = None
            elif t in m.vis and self.raid_prey(t) == 0:
                self.mark(ct, "RAID.clear", m.xy(t), "held=%d" % (r - rj["t0"]))
                rj = self.rj = None
            else:
                if self.adjacent(here, t):
                    bid = m.bid.get(t)
                    p = m.pos(t)
                    try:
                        if bid is not None and ct.get_hp(bid) < ct.get_max_hp(bid) and self.raid_can_pay(ct, r, 1) \
                                and ct.can_heal(p):
                            ct.heal(p)
                            self.stats["raid_heal"] = self.stats.get("raid_heal", 0) + 1
                    except Exception:
                        pass
                    return (t, J_SIEGE)
                st = self.stand_tiles(t)
                if st and self.go(ct, st):
                    return (t, J_SIEGE)
                rj = self.rj = None
        # 2 the best spot by enemy harvesters / lines (my own map)
        cost = ct.get_spike_cost()
        best, bsc, bst = None, None, None
        cands = set()
        for i, (k, rr) in m.ebuild.items():
            if k in (K_HARV, K_CONV, K_SPLIT) and m.bt[i] == T_ENEMY:
                cands.update(m.nb8(i))
        ban = getattr(self, "raid_ban", None)
        if ban is None:
            ban = self.raid_ban = {}
        for t in cands:
            if ban.get(t, -1) > r or not self.raid_spot_ok(t, ec):
                continue
            n = self.raid_prey(t)
            if n < 3:
                continue
            st = self.stand_tiles(t)
            if not st:
                continue
            d = min(m.man(here, v) for v in st)
            # farther from the enemy core = fewer of their healers and turrets near (dev b101: two healers out-healed a
            # spike by their core at r30-37)
            sc = 4 * n - d + min(m.core_cheb(t, ec), 8) + (3 if (rj is not None and rj["t"] == t) else 0)
            if RAID_HEALERS:
                # enemy builders by the prey heal it (4 HP for 1 Ti a round against the spike's 12 every 4 rounds) and
                # answer with a side spike (dev b101 A seed 2 r28-38: two healers, side spike (14,6), spike lost)
                sc -= 6 * sum(1 for b in m.ebot if m.cheb(b, t) <= 2)
            if bsc is None or sc > bsc:
                best, bsc, bst = t, sc, st
        if best is not None:
            if rj is None or rj["t"] != best:
                rj = self.rj = {"s": "go", "t": best, "t0": r}
                self.mark(ct, "RAID.pick", m.xy(best), "prey=%d" % self.raid_prey(best), "score=%d" % bsc)
            if here in bst:
                p = m.pos(best)
                if ct.get_global_resources() >= cost + self.reserve(ct, r):
                    if ct.can_build_spike(p):
                        ct.build_spike(p)
                        self.mark(ct, "RAID.spike", m.xy(best), "prey=%d" % self.raid_prey(best), "cost=%d" % cost)
                        log.dot(ct, p, (255, 255, 0))
                        rj["s"] = "hold"
                        rj["t0"] = r
                    else:
                        ban[best] = r + 30        # refused (a hidden mine or a bot on it)
                        self.rj = None
                return (best, J_SIEGE)
            if self.go(ct, bst):
                return (best, J_SIEGE)
            ban[best] = r + 10
            self.rj = None
        # 3 no spot known: walk the ring around the enemy core (their first harvesters sit there)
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
        return False

    def siege_role(self):
        return self.phase == SIEGE and self.idx is not None and self.idx % 2 == 0 and not self.raider()

    def siege_member(self):
        """Builders on enemy-side duty (the defence reads this: they answer only threats on our core): the siege
        builders and the raider."""
        return self.siege_role() or self.raider()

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
        if not self.siege_role():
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
                    if bid is not None and ct.get_hp(bid) < ct.get_max_hp(bid) and self.raid_can_pay(ct, r, 1) \
                            and ct.can_heal(m.pos(v)):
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
                    if self.raid_can_pay(ct, r, ct.get_sentinel_cost()) and ct.can_build_sentinel(p, fd):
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
