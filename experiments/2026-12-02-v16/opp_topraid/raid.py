"""Enemy-side domain of the v16 builder (RaidMixin): the early raider and the sentinel siege of the enemy core.
Owned store use: claim job J_SIEGE. Builders: number RAID_IDX is the raider (to RAID_END, boards without a pit); number
% 2 == 0 sieges in the SIEGE stance (core.py). Both count as away for the defence (siege_member). Order in the chain:
s_siege, s_raid. docs/build-v16-2026-12-02.md 7, 8.

Rules used (docs/florent-docs.md): a spike hits every enemy on its 8 neighbours for 12 every 4 rounds and may not be
built on a tile touching an enemy core (Spike; R-SPK-02/03); builder build / heal are on orthogonal neighbours only,
heal 4 HP for 1 Ti (Builder Bot); harvester 30 HP, conveyor 20 HP (unit table); Voltium is the only ammo source
(Resources); a sentinel fires a 1-wide line along its facing, 5 straight / 4 diagonal (Sentinel)."""
from fcode import EntityType  # noqa: F401

import log  # noqa: F401
import nav  # noqa: F401
from const import *  # noqa: F401,F403

# the early raider (raid R1, 2026-12-02): opening builder RAID_IDX walks to the enemy side at once and spikes beside the
# enemy's harvesters / lines, then stays by its spike healing it (TF's "sacrifice" post, user review 2026-12-02 00:2x).
RAID_IDX = 1          # the first builder (born r0): speed is the life of a raid (user 2026-12-02 21:xx)
RAID_END = 400        # no raid after this round (the siege stance takes the enemy side)


class RaidMixin:
    def raider(self):
        """The raider while its raid is open: opening builder RAID_IDX on a board without a pit (walking only: a bot
        can never walk across a pit, docs "Islands")."""
        if self.idx != RAID_IDX or getattr(self, "raid_over", False):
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
        if r >= RAID_END:
            self.raid_over = True
            self.mark(ct, "RAID.end", "round")
            return False
        here = self.me(ct)
        ec = m.enemy_core_guess()
        if ec is None:
            return False
        rj = getattr(self, "rj", None)
        # 1 hold: stand by our spike and heal it while it still has prey
        if rj is not None and rj["s"] == "hold":
            t = rj["t"]
            gone = t in m.vis and not (m.bt[t] == T_OWN and m.bk[t] == K_SPIKE)
            if gone:
                self.mark(ct, "RAID.lost", m.xy(t), "held=%d" % (r - rj["t0"]))
                rj = self.rj = None
            elif t in m.vis and self.raid_prey(t) == 0 and not (m.ecore is not None and m.core_cheb(t, ec) == 2):
                self.mark(ct, "RAID.clear", m.xy(t), "held=%d" % (r - rj["t0"]))
                rj = self.rj = None
            else:
                if self.adjacent(here, t):
                    bid = m.bid.get(t)
                    p = m.pos(t)
                    try:
                        if bid is not None and ct.get_hp(bid) < ct.get_max_hp(bid) and ct.can_heal(p):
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
        # the enemy core's ring (R17): spikes two tiles out from the core block (the nearest legal tiles) strike the
        # ring the core spawns its builders on and every conveyor that enters the core (top raiders put 36-60% of their
        # spikes there: Fable 169/422, Merch 149/408, Pantheon 182/305; docs/florent-docs.md 903, 1125)
        seen_core = m.ecore is not None       # only around the core we have seen (not a symmetry guess)
        for dx in range(-3, 5):
            for dy in range(-3, 5):
                x, y = ec[0] + dx, ec[1] + dy
                if seen_core and m.inb(x, y) and m.core_cheb(m.idx(x, y), ec) == 2:
                    cands.add(m.idx(x, y))
        for t in cands:
            if ban.get(t, -1) > r or not self.raid_spot_ok(t, ec):
                continue
            n = self.raid_prey(t)
            ring = seen_core and m.core_cheb(t, ec) == 2
            if ring:
                n += sum(1 for j in m.nb8(t) if m.core_cheb(j, ec) == 1 and m.env[j] not in (E_WALL, E_VOID)
                         and m.bk[j] != K_CORE)
            if n < 3:
                continue
            st = self.stand_tiles(t)
            if not st:
                continue
            d = min(m.man(here, v) for v in st)
            # farther from the enemy core = fewer of their healers and turrets near (dev b101: two healers out-healed a
            # spike by their core at r30-37)
            sc = 4 * n - d + (16 if ring else 0) + (3 if (rj is not None and rj["t"] == t) else 0)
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
        if goals and self.go(ct, goals, hop_ti=self.raid_hop_ti(ct, r)):
            return (here, J_SIEGE)
        return False

    def raid_hop_ti(self, ct, r):
        """The opening hops (R16, launcher study 2026-12-02: Merch / Pantheon's r0 builder builds a launcher at r1 on the
        neighbour nearest the enemy core, is thrown at r2 near the full r^2 26 toward it, again at r3/r4; the launcher
        goes the round it throws): up to two hops before r8 toward the enemy-core ring (point mirror of ours until the
        seen terrain or the core says otherwise, Mem.enemy_core_guess), one launcher price at a time; hop.route takes a
        hop only when it arrives at least GAIN rounds sooner, hop.launcher_turn throws and self-destructs (its +10% scale
        goes; docs/florent-docs.md 1100, 1334)."""
        m = self.mem
        if r >= 8 or getattr(m, "_nhops", 0) >= 2:
            return 0
        try:
            price = ct.get_launcher_cost()
        except Exception:
            return 0
        return price if ct.get_global_resources() >= price + self.reserve(ct, r) else 0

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
