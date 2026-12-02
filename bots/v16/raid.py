"""Enemy-side domain of the v16 builder (RaidMixin): the sentinel siege of the enemy core and line raids.
Owned store use: claim job J_SIEGE, the SIEGE stance (core.py, threshold SIEGE_AMMO here). Builders: idx % 2 == 0
when the stance is SIEGE (siege_member), idx % 4 == 1 for the raider (switch). Order in the chain: s_siege, s_raid.
docs/build-v16-2026-12-02.md 7."""
from fcode import EntityType  # noqa: F401

import log  # noqa: F401
import nav  # noqa: F401
from const import *  # noqa: F401,F403

# one builder spikes enemy harvesters and lines: off (dev e28: 13 against 19 games won, same seed)
RAID_ON = False


class RaidMixin:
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
