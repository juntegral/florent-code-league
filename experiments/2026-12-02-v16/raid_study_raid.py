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
RAID_HEALERS = False  # R2 (off): spots with enemy builders within 2 score lower; dev pairs vs R1 +6 -4 (net +2)
RAID_MODE = "R1"      # study arms (raid_cands): R1 accepted; NONE, SH, SL, SO, WO, TB one rule each
RAID_SYM = True       # R6: with no enemy piece known, walk to the symmetry images of our core-near ore / harvesters
RAID_HEIR = False     # R4 (not measured): a builder born after the raider died takes the raid and its claim slot
RAID_HEIR_END = 250
# R5: the siege and the raid spend above the defence share only (reserve(): one counter-sentinel). Defence finding on
# e41 (= R1): Ti / ammo ~0 when the first enemy sentinel reached our core line, b072 A seed 2: 9 siege sentinels ~900 Ti
# then 5 enemy sentinels in 20 rounds with our Ti ~60.
SIEGE_KEEP = False    # R5 (off): dev pairs vs R1 +2 -12 (net -10)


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

    def raid_line_prey(self, t, k):
        """Enemy pieces on the facing line k (D8 index) of a sentinel on t (5 straight / 4 diagonal, R-TUR-02):
        Voltium harvester 6, Ti harvester 3, conveyor / splitter 1."""
        m = self.mem
        dx, dy = D8[k]
        reach = 4 if dx and dy else 5
        x, y = m.xy(t)
        n = 0
        for j in range(1, reach + 1):
            xx, yy = x + dx * j, y + dy * j
            if not m.inb(xx, yy):
                break
            i = m.idx(xx, yy)
            if m.bt[i] == T_ENEMY:
                kk = m.bk[i]
                if kk == K_HARV:
                    n += 6 if m.env[i] == E_VOLT else 3
                elif kk in (K_CONV, K_SPLIT):
                    n += 1
        return n

    def raid_flow(self, ebs):
        """Enemy line graph from my map: conveyor tile -> harvesters whose stacks pass through it (each harvester's
        output followed along the seen conveyor arrows, mem.bdir). Cutting a conveyor stops every harvester upstream
        (a harvester outputs only into an adjacent building, docs Harvester; a conveyor 20 HP, two spike strikes)."""
        m = self.mem
        W = m.W
        u = {}
        for h in ebs:
            if m.bk[h] != K_HARV:
                continue
            w = 2 if m.env[h] == E_VOLT else 1
            seen = set()
            for c, d in m.nb4(h):
                t = c
                n = 0
                while m.bt[t] == T_ENEMY and m.bk[t] == K_CONV and t not in seen and n < 60:
                    seen.add(t)
                    n += 1
                    dd = m.bdir[t] - 1
                    if dd < 0:
                        break
                    dx, dy = CD[dd]
                    x, y = t % W + dx, t // W + dy
                    if not m.inb(x, y):
                        break
                    nt = m.idx(x, y)
                    if nt == h:
                        break
                    t = nt
            for t in seen:
                u[t] = u.get(t, 0) + w
        return u

    def raid_cands(self, ec, here, rj, r, ban):
        """[(score, tile, kind, face)] for RAID_MODE. R1: the accepted rule (spike, harvesters and lines). Study arms
        (one rule at a time, docs/build-v16-2026-12-02.md 8 study): SH spike by harvesters only, SL spike by lines
        only, SO spike on free enemy-half ore, WO wall on free enemy-half ore, TB sentinel whose line holds the most
        enemy pieces, NONE build nothing."""
        m = self.mem
        mode = RAID_MODE
        out = []
        if mode == "NONE":
            return out
        stick = rj["t"] if rj is not None else None
        ebs = [i for i, (k, rr) in m.ebuild.items() if k in (K_HARV, K_CONV, K_SPLIT) and m.bt[i] == T_ENEMY]
        if mode == "LG":
            u = self.raid_flow(ebs)
            cands = set()
            for i in ebs:
                cands.update(m.nb8(i))
            for t in cands:
                if ban.get(t, -1) > r or not self.raid_spot_ok(t, ec):
                    continue
                mu, nh, nc = 0, 0, 0
                for j in m.nb8(t):
                    if m.bt[j] == T_ENEMY:
                        if m.bk[j] == K_HARV:
                            nh += 6 if m.env[j] == E_VOLT else 3
                        elif m.bk[j] in (K_CONV, K_SPLIT):
                            nc += 1
                            mu = max(mu, u.get(j, 0))
                n = 3 * mu + nh + nc
                if n < 3:
                    continue
                st = self.stand_tiles(t)
                if not st:
                    continue
                d = min(m.man(here, v) for v in st)
                sc = 4 * n - d + min(m.core_cheb(t, ec), 8) + (3 if t == stick else 0)
                out.append((sc, t, "spike", None))
            return out
        if mode in ("R1", "SH", "SL"):
            cands = set()
            for i in ebs:
                cands.update(m.nb8(i))
            for t in cands:
                if ban.get(t, -1) > r or not self.raid_spot_ok(t, ec):
                    continue
                if mode == "R1":
                    n = self.raid_prey(t)
                    if n < 3:
                        continue
                else:
                    nh = nc = 0
                    for j in m.nb8(t):
                        if m.bt[j] == T_ENEMY:
                            if m.bk[j] == K_HARV:
                                nh += 6 if m.env[j] == E_VOLT else 3
                            elif m.bk[j] in (K_CONV, K_SPLIT):
                                nc += 1
                    n = nh if mode == "SH" else nc
                    if n < (3 if mode == "SH" else 2):
                        continue
                st = self.stand_tiles(t)
                if not st:
                    continue
                d = min(m.man(here, v) for v in st)
                sc = 4 * n - d + min(m.core_cheb(t, ec), 8) + (3 if t == stick else 0)
                if RAID_HEALERS:
                    sc -= 6 * sum(1 for b in m.ebot if m.cheb(b, t) <= 2)
                out.append((sc, t, "spike", None))
            return out
        if mode in ("SO", "WO"):
            for t in m.ore:
                if ban.get(t, -1) > r or m.bk[t] != K_NONE or not self.raid_spot_ok(t, ec):
                    continue
                if m.core_d2(t, ec) >= m.core_d2(t, m.core):
                    continue
                if mode == "WO" and self.cuts(t):
                    continue
                near = min([m.cheb(t, i) for i in ebs] + [m.core_cheb(t, ec)])
                if near > 6:
                    continue
                st = self.stand_tiles(t)
                if not st:
                    continue
                d = min(m.man(here, v) for v in st)
                v = (6 if m.env[t] == E_VOLT else 3) + (self.raid_prey(t) if mode == "SO" else 0)
                sc = 4 * v - d - near + (3 if t == stick else 0)
                out.append((sc, t, "spike" if mode == "SO" else "wall", None))
            return out
        if mode == "TB":
            cands = set()
            for i in ebs:
                x0, y0 = m.xy(i)
                for dx in range(-5, 6):
                    for dy in range(-5, 6):
                        if m.inb(x0 + dx, y0 + dy):
                            cands.add(m.idx(x0 + dx, y0 + dy))
            for t in cands:
                if ban.get(t, -1) > r or not self.raid_spot_ok(t, ec) or m.env[t] in (E_TI, E_VOLT):
                    continue
                bk, bn = None, 0
                for k in range(8):
                    n = self.raid_line_prey(t, k)
                    if n > bn:
                        bk, bn = k, n
                if bn < 4:
                    continue
                st = self.stand_tiles(t)
                if not st:
                    continue
                d = min(m.man(here, v) for v in st)
                sc = 4 * bn - d + min(m.core_cheb(t, ec), 8) + (3 if t == stick else 0)
                out.append((sc, t, "sent", bk))
            return out
        return out

    def raid_sym_goals(self):
        """Stand tiles beside the images of our core-near ore and our harvesters under the map's symmetry (every map
        is rotation- or mirror-symmetric, docs "Maps are symmetric"): the enemy's first harvesters sit on the image of
        the ore by our core (user 2026-12-02 18:xx: know the map, use the symmetry). The symmetry: the one that maps our
        core onto the seen enemy core, else the first one our seen terrain has not ruled out (Mem._sym_check). Images
        already seen are left out (what stands there is in my map)."""
        m = self.mem
        sym = None
        if m.ecore is not None:
            for c in m.syms + ["rot", "mx", "my"]:
                if m.core_image(c) == m.ecore:
                    sym = c
                    break
        elif m.syms:
            sym = m.syms[0]
        self.raid_sym = sym
        if sym is None:
            return set()
        src = {o for o in m.ore if m.core_cheb(o, m.core) <= 6} | set(m.harv)
        goals = set()
        for o in src:
            t = m.image(o, sym)
            if m.env[t] != E_UNK:
                continue
            for v, d in m.nb4(t):
                if m.walkable(v) and v not in self.danger:
                    goals.add(v)
        return goals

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
        # 1 hold: stand by our spike / sentinel and heal it while it still has prey
        if rj is not None and rj["s"] == "hold":
            t = rj["t"]
            kk = K_SENT if rj.get("kind") == "sent" else K_SPIKE
            gone = t in m.vis and not (m.bt[t] == T_OWN and m.bk[t] == kk)
            prey = self.raid_line_prey(t, rj["face"]) if kk == K_SENT else self.raid_prey(t)
            if gone:
                self.mark(ct, "RAID.lost", m.xy(t), "held=%d" % (r - rj["t0"]))
                rj = self.rj = None
            elif t in m.vis and prey == 0:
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
        # 2 the best spot (my own map; what counts depends on RAID_MODE)
        ban = getattr(self, "raid_ban", None)
        if ban is None:
            ban = self.raid_ban = {}
        best, bsc, bst, bkind, bface = None, None, None, None, None
        for sc, t, kind, face in self.raid_cands(ec, here, rj, r, ban):
            if bsc is None or sc > bsc:
                best, bsc, bkind, bface = t, sc, kind, face
        if best is not None:
            bst = self.stand_tiles(best)
            if rj is None or rj["t"] != best:
                rj = self.rj = {"s": "go", "t": best, "t0": r, "kind": bkind, "face": bface}
                self.mark(ct, "RAID.pick", m.xy(best), "prey=%d" % self.raid_prey(best), "score=%d" % bsc,
                          "kind=%s" % bkind)
            if here in bst:
                p = m.pos(best)
                cost = ct.get_spike_cost() if bkind == "spike" else ct.get_barrier_cost() if bkind == "wall" \
                    else ct.get_sentinel_cost()
                if ct.get_global_resources() >= cost + self.reserve(ct, r):
                    ok = False
                    if bkind == "spike" and ct.can_build_spike(p):
                        ct.build_spike(p)
                        ok = True
                    elif bkind == "wall" and ct.can_build_barrier(p):
                        ct.build_barrier(p)
                        ok = True
                    elif bkind == "sent" and ct.can_build_sentinel(p, DIR8[bface]):
                        ct.build_sentinel(p, DIR8[bface])
                        ok = True
                    if ok:
                        tag = {"spike": "RAID.spike", "wall": "RAID.wall", "sent": "RAID.sent"}[bkind]
                        self.mark(ct, tag, m.xy(best), "prey=%d" % self.raid_prey(best), "cost=%d" % cost,
                                  "mode=%s" % RAID_MODE)
                        log.dot(ct, p, (255, 255, 0))
                        if bkind == "wall":
                            ban[best] = r + 1000
                            self.rj = None
                        else:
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
        # 3 no spot known: the mirror image of our own core-near ore / harvesters (R6, RAID_SYM), else the ring around
        # the enemy core (their first harvesters sit there)
        if RAID_SYM:
            goals = self.raid_sym_goals()
            if goals and self.go(ct, goals):
                if not getattr(self, "raid_sym_dl", False):
                    self.raid_sym_dl = True
                    self.mark(ct, "RAID.sym", self.raid_sym or "-", "goals=%d" % len(goals))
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
