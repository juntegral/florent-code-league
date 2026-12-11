"""Economy domain of the v16 builder (EconMixin): ore choice, harvester + conveyor chain, repair of cut lines,
pulse, retiring idle builders. Owned store use: claim jobs J_ORE / J_FIX / J_PULSE (claim slots 8-15 are per
builder, shared by all domains). Titanium: spends only above reserve() (defence share). Spawn budget: core.py calls
spawn_want() here. Order in the chain: s_repair, s_econ, s_pulse, s_retire. docs/build-v16-2026-12-02.md 7."""
from fcode import EntityType, GameConstants  # noqa: F401

import comms
import log  # noqa: F401
import nav  # noqa: F401
from const import *  # noqa: F401,F403

# Race maps, where no enemy can reach us (uncrossable pit, race()): the score is titanium collected (R-TIE-01) and
# every pulse costs the harvester price at our scale, so builders (+20% each) leave as soon as the build-out is done,
# builders that left are not replaced, and Voltium ore (ammo only, no siege across a pit) is not taken (E1).
RACE_IDLE = 6        # idle rounds before a builder leaves on a race map (30 elsewhere)
RACE_KEEP = 1        # builders that always stay on a race map (2 elsewhere)
# A rebuilt harvester gives its stack at once but starts its 4-round clock again (R-HAR-02), so a pulse every round
# nets +7.5 per pulse while scattered pulses mostly shift the clock (b48 A: 465 pulses, 700 Ti less than v75's 489 in
# one burst at the same scale). Race maps start a burst only when the stock lasts to r1000 (burst_start), then pulse
# every round until the stock is gone; from r900 any stock starts one.
# A pulse goes on a harvester whose lines carry fewer than LINE_CAP harvesters (a pulsed stack needs a free slot).
# On a shared line its stacks queue behind the others (a conveyor moves one a round), so a pulse there gains about 5 instead of 7.5,
# but stock left at r1000 is worth nothing (dev head b226 B CUTT: two harvesters on one line, no pulse all game,
# 4,419 in stock, lost 2,470 to 2,530 collected; b214 A v75 3,804 in stock). E5: dev set 54-42 -> 57-39.
RETIRE_R = 800       # from this round idle builders leave off race maps too (s_retire); the core sends none after them
RETIRE_KEEP = 2      # builders that always stay off race maps
PULSE_TRAPPED = 20  # rounds in a row with no path to the pulse harvester before a walled-in keeper leaves (s_pulse)
PULSE_BURST = 200    # cap of the burst start (burst_start: the stock that lasts one pulse a round to r1000)
# H4 (experiments/2026-12-04-ideas batch1 H4, weak; user ok 2026-12-04 20:4x): on a map with few Voltium tiles a
# harvester of ours on one by the enemy holds the tile (one harvester a tile, docs 1227) and the enemy's sentinels
# have fewer places to draw ammo from. Server v153: Merch used 1-2 of tjorn's 4 Voltium tiles ((12,15) r175, sentinel
# r298, core r356); we built ours later and on our side ((9,15) r188).
VD_TILES = 4          # Voltium tiles on the map at most (batch1 H4: with 6-8 holding one does not deny the rest)
VD_LATE = 150         # before this round (batch1 H4; the 8 losses' late Voltium harvesters stood r165-r206)
VD_NEAR = 6           # a builder within this walk (Manhattan) of the tile takes it (batch1 H4)
VD_SLOW = 60          # rounds one builder tries one tile (s_econ drops an ore job after 60: "slow")


def spawn_want(core, r, ti, threat, cost, alive):
    """The builder budget (called by core.Core.spawn): opening builders first (user F1 #2), killed ones replaced, more
    hands only with unspent titanium and no idle builder.

    No extra builders while a threat is at home (E4, once up to b0 + 2): each costs the builder price and +20% on every
    later build while it lives, and the titanium is what the counter-sentinel / spikes / harvesters need then (dev set
    46-50 -> 54-42; b072 A CUTT: two defenders r60/r67 left Ti 40 and 9 harvesters at r100, without them 158 and 11).
    Killed builders are still replaced (alive < b0)."""
    b0 = core.b0()
    if core.island:
        # opening only: a builder that left on purpose is not replaced. With none left (the keeper walled itself in
        # and left, s_pulse TRAPPED) one more comes: the stock is only worth something once pulsed (R-TIE-01).
        return alive < b0 and (core.spawned < b0 or alive == 0)
    # late, with RETIRE_KEEP or more alive and nothing at home: a builder gone is one that retired (s_retire: idle 30
    # rounds, it leaves to take its +20% off every price), not one to replace. Health check 2026-12-04 gotland A:
    # RETIRE r800/819/821/847, spawns r821/824/849/957; the new one pulsed 101 times on a saturated line at 20 a round.
    if r >= RETIRE_R and alive >= RETIRE_KEEP and not threat and getattr(core, "heal", 0) < 3:
        return False
    if alive < b0:
        return True                                   # opening / replacement
    # the core is being shot (healers wanted >= 3: a sentinel / gunner on a core line or a fast drop, core.py) and the
    # titanium is there: more hands at the core, each heals 4 a round for 1 Ti (docs/florent-docs.md 1430) and spawns on
    # the core ring. Server v121 vs The Flotte Experience (13-17 burst): four core kills at r141-195 by 2-4 sentinels
    # placed within 5 rounds by our core; dovre B r114-167 we held 511-557 Ti, all five builders 6-26 tiles out, 43
    # heals against 18 a round; the home-threat stop above kept the core from spawning healers.
    # Not from the opening stock: server v133 vs TF tjorn B, a sentinel at r9 three tiles from our core, four builders
    # spawned r10-r13 took 269 Ti to 55 with one harvester and its line unfinished; 0 Ti collected by r154.
    if getattr(core, "heal", 0) >= 3 and alive < 8 and ti >= cost + 150:
        return True
    if r >= 80 and alive < 8 and ti >= cost + 200 + 20 * alive and core.board.idle_claims(r) == 0 \
            and not core.island:
        return True                                   # unspent titanium: more hands
    return False


class EconMixin:
    def race(self):
        """No enemy can reach us: a pit no launcher can throw over (get_pit / pit_crossable)."""
        return self.mem.pit is not None and not getattr(self, "_crossable", True)

    def burst_start(self, ct, r):
        """Stock that lasts one pulse every round from now to r1000: per round the pulse costs the harvester price,
        gives a stack (10) and takes that harvester's own 2.5 / round, while the passive 2.5 and the other Ti
        harvesters (2.5 each) come in. One burst to the end has one clock shift instead of many (PULSE_BURST)."""
        hc = ct.get_harvester_cost()
        m = self.mem
        nh = sum(1 for h in m.harv if m.env[h] == E_TI and h not in m.broken)
        d = hc - 10 + 2.5 - 2.5 * nh - 2.5
        # x0.85: an early start only splits the burst once more; a late one leaves stock at r1000 (b48 A: 522 left)
        return max(hc, min(PULSE_BURST * hc, 0.85 * (1000 - r) * d)) if d > 0 else hc

    def lower_alive(self, r):
        """Another builder with a fresh claim in a lower slot than ours."""
        w = self.board.words
        for k in range(self.slot):
            v = w[S_CLAIM0 + k]
            if (v & 1) and ((r - ((v >> 13) & 1023)) & 1023) <= 2:
                return True
        return False

    def busy_chain(self):
        j = self.job
        # a chain laid out from the core before its harvester (s_econ, job "out") is as busy as one laid home after it:
        # left half done it is conveyors that feed nothing
        return j is not None and j["k"] == "ore" and (j.get("h") or bool(j.get("out") and j.get("path")))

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
                # kept past the report's 4 rounds (round r - 5: heard, not seen, so report() does not send it on):
                # server v130 vs TF aland A, (12,4) empty 386 rounds, our builders within 16 of it for 382, in sight
                # for 68 (scratchpad tfan/gapseen.py)
                m.net.setdefault(t, d)
                m.broken.setdefault(t, ("c", d, r - 5))
            elif kind == TH_HARV and t not in cands and (t not in m.vis or m.bk[t] == K_NONE):
                cands[t] = ("h", 0)
        if not cands:
            return self.s_look(ct, r, here)
        best, bd = None, 99
        for i in m.order(cands):
            kind, d = cands[i]
            if m.spike_danger(i) and (kind == "h" or self.siege_member() or not self.stand_tiles(i) or
                                      (m.bk[i] == K_SPIKE and m.bt[i] == T_OWN) or
                                      ct.get_global_resources() < ct.get_conveyor_cost() + self.reserve(
                                          ct, r, spike=True, econ=True)):
                continue                      # kill the enemy spike first, then rebuild the harvester (user F1 #3)
            # the relink does not keep the spike price back (spike=True): the spike answer spends titanium the moment
            # the stock reaches a spike's price (defense 1346: spike + reserve(spike=True)), so a 3 Ti conveyor waiting
            # for spike price + 3 never got it while the answer could not be placed either, and the cut line that
            # would pay for both stayed dead. Server 1f53e278 g2 (lofoten B): spike (22,19) on our trunk cut 4 of 7
            # harvesters r330-r373, stock 24-53 r360-r420, relink only r388-r401 (experiments/2026-12-04-health2)
            # a line tile under an enemy spike: put the conveyor back (3 Ti) from a stand out of the spike's reach. The
            # spike takes it in 2 shots (20 HP, 12 per 4 rounds) while the line it closes carries 2.5 Ti a round per
            # harvester. Server v133 top-5: the top teams set spikes beside our core's inlets and lines (Merch hallands
            # A (4,2)(4,0) on core (1,1): 0 Ti collected r200-r1000; Clankers aland B (28,23) by core (27,27) from r73:
            # 4-5 harvesters cut, 0 Ti r200-r800); s_repair skipped every such tile (scratchpad chainend.py, gapwhy.py).
            # Not the raider or the siege builders (local b208 A TOPR: the raider came home to put (6,4) back 6 times
            # r41-r95 instead of spiking their harvesters, core won r268 -> core lost r136), and not below the reserve
            # (the spike answer's price: without it 121-65 against 134-52 on the local 186).
            if kind == "c" and m.spike_danger(i) and not self.fix_pays(i, d):
                continue                      # a rebuild there carries nothing before the spike takes it (fix_pays)
            if kind == "c" and not self.carried(i):
                # no standing harvester of ours upstream: the conveyor would carry nothing (carried). Not rebuilt, and
                # our own spike / mine / barrier on the tile is not cleared for it (FIX.clear below). The harvester
                # comes back first (kind "h", s_econ), then this tile is carried again.
                if self.ban.get(("dead", i), -1) <= r:
                    self.ban[("dead", i)] = r + 50
                    self.mark(ct, "ECON.deadline", "fix", m.xy(i))
                continue
            if kind == "h" and m.fire_line(i):
                # a harvester (30 HP) on an enemy sentinel's line dies to two shots (18 each): server v122 vs TF tjorn
                # A, harvester (9,16) built 78 times under the sentinel at (14,16) (157 shots), lost 2,140 to 2,490
                continue
            if i in m.vis and m.bk[i] != K_NONE and not (m.bk[i] in (K_MINE, K_SPIKE, K_BAR) and m.bt[i] == T_OWN):
                if m.bt[i] == T_OWN and ((kind == "c" and m.bk[i] == K_CONV) or (kind == "h" and m.bk[i] == K_HARV)):
                    m.broken.pop(i, None)
                continue
            if self.ban.get(("fix", i), -1) > r:
                continue
            dd = m.man(here, i)
            if dd < bd:
                best, bd = i, dd
        if best is None or bd > 16:
            return self.s_look(ct, r, here)
        if self.busy_chain() and bd > 6:
            return False
        i = best
        kind, d = cands[i]
        p = m.pos(i)
        if self.adjacent(here, i):
            # our own mine, spike or barrier on the lost line tile: free to destroy (R-DES-01), the line comes first
            # (not our spike on a tile an enemy spike reaches: that one answers it, the filter above)
            if m.bk[i] in (K_MINE, K_SPIKE, K_BAR) and m.bt[i] == T_OWN and ct.can_destroy(p):
                ct.destroy(p)
                if m.bk[i] != K_MINE:
                    self.mark(ct, "FIX.clear", m.xy(i), "k=%d" % m.bk[i])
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
            # the build did not go in: wait beside the tile while the reason passes by itself - titanium below this
            # piece's price (conveyor 3 / harvester 20 Ti x scale, docs/florent-docs.md 1219, 1259, 1334) or a builder
            # standing on it (976) - else ban the tile. A fixed 40 Ti did not scale: local v16 vs v75 (dev rot_12x12,
            # my_30x30) a harvester rebuild at 40-49 Ti with the price at 70-74 was banned 15 rounds instead of waited for
            # (experiments/2026-12-04-thresholds/econ_raid_builder.md)
            price = ct.get_conveyor_cost() if kind == "c" else ct.get_harvester_cost()
            if ct.get_global_resources() < price or ct.get_tile_builder_bot_id(p) is not None:
                return (i, J_FIX)
            self.mark(ct, "FIX.ban", m.xy(i), kind, "ti=%d" % ct.get_global_resources(), "price=%d" % price)
            self.ban[("fix", i)] = r + 15
            return False
        stands = self.stand_tiles(i)
        if here == i:
            stands = self.stand_tiles(i)
        self.far = False
        self.detour_cap = 10
        moved = self.go(ct, stands)
        self.detour_cap = None
        if moved:
            return (i, J_FIX)
        self.ban[("fix", i)] = r + (30 if self.far else 10)
        return False

    def fix_pays(self, i, d):
        """Line tile i (arrow d) in an enemy spike's reach: put back only when the line through it can carry stacks
        before the spike's next two shots take the conveyor again. That needs the tile it feeds to be our core or a
        conveyor that reaches it, a standing harvester of ours upstream, and at most two of our line tiles in the reach
        of the spikes on i (one builder cannot keep more alive between shots). Local v16 vs the Clankers puppets
        (server v135/v136 moves): fano A, spike (2,6) beside five tiles of our only line, 20 rebuilds r32-r98 and 50 Ti
        collected all game; dovre A, spikes on our core inlets (5,3)/(3,5) from r70, (9,6)/(9,7) rebuilt every 8 rounds
        r254-r372+ under spike (8,7), the passive 2.5 Ti a round gone and our Ti held at 20-40 against a 50 spike price;
        server v135/v136 vs Clankers: 173 conveyors (1,252 Ti) built in enemy spike reach in 14 games, tjorn A (8,15)
        12 times after both harvesters it served had died (scratchpad agL/inreach.py, dbg_dovre)."""
        m = self.mem
        W = m.W
        dx, dy = CD[d]
        x, y = i % W + dx, i // W + dy
        if not m.inb(x, y):
            return False
        nxt = m.idx(x, y)
        if m.core is None or not (nxt in m.core_tiles(m.core) or nxt in m.connected()):
            return False
        spk = [j for j, (k, _) in m.eturret.items() if k == K_SPIKE and m.cheb(i, j) <= 1]
        if sum(1 for t in m.net if any(m.cheb(t, j) <= 1 for j in spk)) > 2:
            return False
        return self.carried(i)

    def carried(self, i):
        """Line tile i (a conveyor / splitter of ours, standing or lost) has a standing harvester of ours upstream: walk
        back from i over the remembered belts (m.net arrows) and standing splitters of ours that point at the tile
        before, then look for a standing own harvester beside any of them (the walk fix_pays used, now for all line
        work). A line with none carries nothing: its rebuilds and heals buy no income. Server v148 vs Coreflood /
        Fable / jazz (experiments/2026-12-04-v148econ, heals.txt / trap.txt): after enemy spikes killed our first
        harvesters at r39-65, hallands B healed such conveyors 512 times and samso B rebuilt them for 1,026 Ti, and the
        stock reached a harvester's price plus the reserve in 14-64 of 1000 rounds; samso B collected 430 all game."""
        m = self.mem
        c = getattr(self, "_carry", None)
        if c is None or c[0] != m.round:
            c = self._carry = (m.round, {})
        if i in c[1]:
            return c[1][i]
        W = m.W
        up, todo = {i}, [i]
        while todo and len(up) < 200:
            u = todo.pop()
            for v, _ in m.nb4(u):
                if v in up:
                    continue
                if v in m.net:
                    ex, ey = CD[m.net[v]]
                    if (v % W + ex, v // W + ey) != (u % W, u // W):
                        continue
                elif not (m.bk[v] == K_SPLIT and m.bt[v] == T_OWN):
                    continue
                up.add(v)
                todo.append(v)
        ok = False
        for h in m.harv:
            if h in m.broken or not (m.bk[h] == K_HARV and m.bt[h] == T_OWN):
                continue
            if any(v in up for v, _ in m.nb4(h)):
                ok = True
                break
        c[1][i] = ok
        return ok

    def s_look(self, ct, r, here):
        """No repair at hand: go and see a remembered line tile behind a stalled stack (mem.see_stalls doubt) within 12
        tiles. Once in sight, sense() finds it standing or missing (then broken, or the harvesters behind it relink)."""
        m = self.mem
        if not m.doubt or self.busy_chain():
            return False
        best, bd = None, 13
        for u in m.order(m.doubt):
            if self.ban.get(("fix", u), -1) > r or u in self.danger:
                continue
            dd = m.man(here, u)
            if dd < bd:
                best, bd = u, dd
        if best is None:
            return False
        self.far = False
        self.detour_cap = 10
        moved = self.go(ct, self.stand_tiles(best))
        self.detour_cap = None
        if moved:
            return (best, J_FIX)
        self.ban[("fix", best)] = r + 20
        return False

    def s_pulse(self, ct, r):
        """No ore left to take and titanium in stock: destroy and build again a Ti harvester beside a receiver, one
        stack collected per build (docs/build-own-econ-plan-2026-12-02.md 1: how the copied orders end with ~0 stock;
        v15 ends b160 with 186 in stock and 36,490 collected, v16 with 21,977 and 21,880)."""
        n = self.pulse_need
        job = self.djob if (self.djob is not None and self.djob.get("k") == "pulse") else None
        burst = self.race()
        if not n:
            if not (burst and job is not None and ct.get_global_resources() >= ct.get_harvester_cost()):
                if job is not None:
                    self.djob = None
                return False
        m = self.mem
        here = self.me(ct)
        if job is None and burst and r < 900 and ct.get_global_resources() < self.burst_start(ct, r):
            # race map: pulse in long bursts only (see PULSE_BURST). The keeper (lowest live slot) waits here, after
            # exploring, so the stock is not spent on mines (+1% scale each, b48 A: pulse 29 -> 32) meanwhile. The
            # others leave after RACE_IDLE such rounds (b160 A: 3 extra builders laid 9 mines and stayed to r600).
            res = self.s_explore(ct, r)
            if res:
                return res
            if self.lower_alive(r):
                self.rwait = getattr(self, "rwait", 0) + 1
                if self.rwait >= RACE_IDLE and self.board.alive_claims(r) > RACE_KEEP and not self.home \
                        and not self.heal_need:
                    self.mark(ct, "RETIRE", "race-wait=%d" % self.rwait)
                    ct.self_destruct()
                    return True
            return res if res else (here, 0)
        if job is None:
            taken = [m.idx(x, y) for (x, y, j) in self.board.claims(r, 2, self.slot) if j == J_PULSE and m.inb(x, y)]
            if len(taken) >= n:
                return False
            foot = set(m.core_tiles(m.core)) if m.core is not None else set()
            conn = m.connected()
            load, inlet = m.loads()
            # any harvester whose lines all have room (load below LINE_CAP, mem.loads: counted harvesters, or LINE_CAP
            # for a line seen full) is a pulse site: the least loaded first (a line with the harvester alone, or the
            # core itself), then the nearest. Only a load of 1 was taken first before (others 2-3 as a fallback, none
            # beside the core): health check 2026-12-04 inari B r400 loads 13.5/8/5/5/4.5/1, 48.6k Ti unspent.
            best, bk = None, None
            for h in m.order(m.harv):
                if h in taken or h in m.broken or m.env[h] != E_TI:
                    continue
                if not (m.bk[h] == K_HARV and m.bt[h] == T_OWN):
                    continue
                atcore = False
                lmax = -1
                for v, d in m.nb4(h):
                    if v in foot:
                        atcore = True
                    elif v in conn:
                        lmax = max(lmax, load.get(inlet.get(v), 9))
                if (not atcore and lmax < 0) or lmax >= LINE_CAP:
                    continue        # no receiver, or a line full of other stacks: the pulsed stack would wait
                st = self.stand_tiles(h)
                if not st:
                    continue
                key = (max(lmax, 1), min(m.man(here, v) for v in st) - 12 * atcore)
                if bk is None or key < bk:
                    best, bk = h, key
            if best is None:
                self.pulse_none = r           # pick_ore: crowded lines get a line of their own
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
            self.pfail = 0
            cost = ct.get_harvester_cost()
            if ct.get_global_resources() < cost + self.reserve(ct, r, econ=True):
                if burst and r < 900:
                    self.djob = None          # burst over: wait for the next one off the job
                    return False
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
            self.pfail = 0
            return (h, J_PULSE)
        self.djob = None
        # race map, no way to the pulse harvester for PULSE_TRAPPED rounds in a row: this builder is walled in by its
        # own harvesters (they block movement; b126 seed 1: the keeper shut itself in at r78 with 3 harvesters on a
        # dead-end line, the others had left, 9,787 Ti unspent and 7,290 vs 10,020 collected). It leaves so the core
        # sends a free one (spawn_want: island with no builder alive).
        self.pfail = getattr(self, "pfail", 0) + 1
        if burst and self.pfail >= PULSE_TRAPPED and r < 960 \
                and ct.get_global_resources() >= ct.get_builder_bot_cost() + ct.get_harvester_cost():
            self.mark(ct, "TRAPPED", "fail=%d" % self.pfail, m.xy(h))
            ct.self_destruct()
            return True
        return False

    # ================================================================ 7 economy
    def voltdeny(self, ct, r, here):
        """H4: a lone harvester (no chain: it only holds the tile) on a Voltium tile on the enemy's side (nearer the
        enemy core than ours) within VD_NEAR of this builder, before VD_LATE, on a map with at most VD_TILES Voltium
        tiles, once our first home line feeds the core (earning) and not in an enemy spike's reach. The map's Voltium
        count is the tiles seen plus their images under the settled symmetry (one candidate left); tiles neither seen
        nor imaged are not counted (unverified on maps whose middle is out of sight until late)."""
        m = self.mem
        if r >= VD_LATE or m.core is None or len(m.syms) != 1 or not self.earning():
            return None
        ec = m.enemy_core_guess()
        if ec is None:
            return None
        volt = set()
        for o in m.ore:
            if m.env[o] == E_VOLT:
                volt.add(o)
                volt.add(m.image(o, m.syms[0]))
        if not volt or len(volt) > VD_TILES:
            return None
        tried = getattr(self, "vd_tried", None)
        if tried is None:
            tried = self.vd_tried = {}
        best = None
        for o in volt:
            if m.core_d2(o, ec) >= m.core_d2(o, m.core) or m.man(here, o) > VD_NEAR:
                continue
            if r - tried.get(o, r) > VD_SLOW:
                continue
            if m.env[o] not in (E_VOLT, E_UNK) or m.bk[o] != K_NONE or o in m.ebot or m.spike_danger(o) \
                    or m.fire_line(o):
                continue
            if best is None or m.man(here, o) < m.man(here, best):
                best = o
        if best is None:
            return None
        o = best
        tried.setdefault(o, r)
        if self.adjacent(here, o):
            if m.env[o] != E_VOLT:
                return None
            if ct.get_global_resources() < ct.get_harvester_cost() + self.reserve(ct, r, econ=True):
                return None                       # the titanium goes to our own lines first
            p = m.pos(o)
            if ct.can_build_harvester(p):
                ct.build_harvester(p)
                m.harv.add(o)
                self.mark(ct, "ECON.voltdeny", m.xy(o), "ec=%d,%d" % ec, "volt=%d" % len(volt),
                          "d_e=%d" % m.core_d2(o, ec), "d_us=%d" % m.core_d2(o, m.core))
                return (o, J_ORE)
            return None
        if self.go(ct, self.stand_tiles(o)):
            return (o, J_ORE)
        return None

    def s_econ(self, ct, r):
        m = self.mem
        here = self.me(ct)
        vd = self.voltdeny(ct, r, here)
        if vd is not None:
            return vd
        job = self.job
        if job is not None and job["k"] != "ore":
            self.job = job = None
        if job is None:
            job = self.pick_ore(ct, r)
            if job is None:
                return self.chase_hint(ct, r)
            self.job = job
        o = job["o"]
        p = m.pos(o)
        if job.get("re") and self.linked(o):
            # a relink whose harvester reaches the core again (a gap put back, or our memory of the line was stale):
            # done, before the new chain overwrites conveyors of a working line
            self.mark(ct, "ECON.relinked", m.xy(o))
            self.job = None
            return (o, J_ORE)
        # ---- harvester
        if not job["h"]:
            if m.bk[o] == K_HARV and m.bt[o] == T_OWN:
                job["h"] = True
            elif m.bk[o] != K_NONE or m.spike_danger(o) or m.fire_line(o) or (o in m.ebot):
                self.drop(ct, r, "taken")
                return False
            elif r - job["t0"] > 60:
                self.drop(ct, r, "slow")
                return False
            else:
                # chain first, harvester last: the conveyors are laid from the receiver end (core or a line with room)
                # out to the ore, and the harvester goes up beside the last one, linked from its first stack. A harvester
                # gives its 10 Ti only to an adjacent building that takes it (docs/florent-docs.md 1215-1219), so one
                # standing before its chain earns nothing while its 20 Ti x scale and its +5% on every later price are
                # already paid (1219, 1388); and the builder walks the chain once (out, ending at the ore, next to the
                # next ore) instead of out empty and back laying it. Server top-5 v139/v140 vs Clankers / Merch / TF /
                # Fable, 56 games r0-r200 (scratchpad agE/econ/hl.py): our harvesters waited a median 12 rounds (mean
                # 21) from placement to their first link, theirs 0 (mean 6.5, 79% within 4 rounds); we placed more by
                # r100 (4.2 to 3.9) and had fewer linked at r150 (2.4 to 3.1); linked share of life 0.67 to 0.83.
                # A conveyor takes a move and a build (2 rounds each, both orders), so the line feeds the core at
                # walk(here -> first end) + 2L either way: the builder starts at the nearer end, chosen once per job.
                # Out from a far-out builder walked it back to the core first (local aland A vs v75: (6,14) picked
                # from (4,10) at r25, first conveyor at the core r29).
                if job.get("out") is None:
                    if job.get("path") is None:
                        self.plan_chain(ct, job)
                        if job.get("sealskip"):
                            self.job = None
                            return False
                    pth = job["path"]
                    job["out"] = not pth or m.man(here, pth[-1][0]) <= m.man(here, o)
                    # ... but an ore an enemy builder can reach (one tile a round from its core) before our chain is
                    # done is taken first: a harvester holds the tile (docs/florent-docs.md 1227), a chain does not.
                    # Local Clankers puppet cl139_tjorn_B: (13,16), L=5, enemy core 10 away, chain out from r4, their
                    # harvester on it at r14; 0 Ti collected by r200 (harvester first: 1,020).
                    ec = m.enemy_core_guess()
                    if job["out"] and pth and ec is not None and \
                            m.core_cheb(o, ec) <= m.man(here, pth[-1][0]) + 2 * len(pth):
                        job["out"] = False
                    if not job["out"]:
                        job["path"] = None        # planned again once the harvester stands, as before
                if job["out"]:
                    res = self.lay_chain(ct, r, job, o, here, out=True)
                    if res is not None:
                        return res
                # stand off ore: a builder waiting on a free ore tile blocks the harvester another builder wants there.
                # Local inari B CUTT r60-120: two builders stood on (37,2) and (37,3), each on the other's ore, neither
                # could build, until both dropped at the 60-round limit (3,700 Ti in stock by r150).
                stands = self.stand_tiles(o)
                dry = {v for v in stands if m.env[v] not in (E_TI, E_VOLT) or m.bk[v] != K_NONE}
                if self.adjacent(here, o) and here not in dry and dry and m.env[here] in (E_TI, E_VOLT):
                    if self.go(ct, dry):
                        return (o, J_ORE)
                if self.adjacent(here, o):
                    if ct.get_global_resources() < ct.get_harvester_cost() + self.reserve(
                            ct, r, spike=not self.earning() and not self.unseal, econ=True):
                        return (o, J_ORE)        # titanium kept for the answer to a turret on our core
                    if ct.can_build_harvester(p):
                        ct.build_harvester(p)
                        m.harv.add(o)
                        job["h"] = True
                        self.mark(ct, "ECON.harv", m.xy(o), "L=%d" % job["L"])
                        return (o, J_ORE)
                    return (o, J_ORE)            # wait for titanium beside the ore
                if self.go(ct, dry or stands):
                    return (o, J_ORE)
                job["fail"] = job.get("fail", 0) + 1
                if job["fail"] > 4:
                    self.drop(ct, r, "unreachable")
                return (o, J_ORE)
        # ---- chain
        return self.lay_chain(ct, r, job, o, here)

    def lay_chain(self, ct, r, job, o, here, out=False):
        """One step of the chain of ore job `job` (ore tile o). out=False: from the harvester toward the core
        (relinks, and a first chain whose harvester stands). out=True: from the receiver end out to the ore, before
        the harvester (s_econ); returns None once every conveyor stands, so the caller builds the harvester."""
        m = self.mem
        if job.get("path") is None:
            self.plan_chain(ct, job)
            if job.get("sealskip"):
                self.job = None
                return (o, J_ORE)
        path = job["path"]
        end = -1 if out else 0                # the end of the plan built next
        while path:
            t, d = path[end]
            if m.bk[t] == K_CONV and m.bt[t] == T_OWN and m.bdir[t] == d + 1:
                path.pop(end)
                continue
            break
        # the plan crossed tiles not yet seen (nav.chain_ok takes them as open); once one shows as wall or ore, plan
        # again. Without this the line was built into the wall and stood there: server v133 top-5 35 games, 31 of our
        # conveyors faced a wall (theirs 1; scratchpad wallconv.py), Clankers lofoten B r124-r1000 0 Ti collected
        # with 3 harvesters on a line ending at wall (7,19); local dovre A TOPR (13,20) west into wall (12,20) r108.
        if path and any(m.env[t] in (E_WALL, E_VOID, E_TI, E_VOLT) for t, _ in path):
            job["path"] = None
            job["wall"] = job.get("wall", 0) + 1
            self.mark(ct, "ECON.wall", m.xy(o), job["wall"])
            if job["wall"] > 8:
                self.drop(ct, r, "wall")
            return (o, J_ORE)
        # every tile still to build, not only the next one: a building that went up on the route after the plan (our
        # own DEF spike, an enemy piece) stops the chain before more conveyors are laid into it. Server r130c5 lofoten
        # A: our spike (12,11) at r357, then conveyors (14,11),(13,11) laid west into it at r365-367 (path[0] was
        # checked alone). Our own spike / barrier with no enemy near (nav.own_clear) is cleared when we get there.
        # An own conveyor on the route that now reaches the core in another direction is a working line, not the dead
        # piece the plan took it for (nav.chain_ok overwrites only unconnected ones): turning it loops or cuts that line.
        # Local lofoten A vs v75 r400-404 (x1 set): our spike (3,20) closed a line, a plan reversed its x=5 run; once
        # the spike was cleared we built (5,20) north into (5,19) south, harvesters (3,23),(4,23),(3,24) in a loop.
        bad = None
        conn = m.connected()
        for t, d in path:
            k = m.bk[t]
            if k == K_NONE or (m.bt[t] == T_OWN and k == K_MINE) or nav.own_clear(m, t):
                continue
            if m.bt[t] == T_OWN and k == K_CONV and (t not in conn or m.bdir[t] == d + 1 or t == job.get("reaim")):
                continue
            bad = t
            break
        if bad is not None or (path and self.loops(path)):
            job["path"] = None
            job["replan"] = job.get("replan", 0) + 1
            self.mark(ct, "ECON.block" if bad is not None else "ECON.loop", m.xy(o),
                      m.xy(bad) if bad is not None else "", job["replan"])
            if job["replan"] > 5:
                self.drop(ct, r, "blocked")
            return (o, J_ORE)
        if path and job.get("refull", 0) < 6:
            # the line this chain joins filled up while we built (other builders' chains, merged lines): local inari
            # v75, links joined lines already carrying 5-10 harvesters (inlets 15/14/3/3/2.5/1.5/1 at r600 against
            # 4 each for Clankers, experiments/2026-12-03-v16/inlet_loads.py); plan again onto a line with room
            lt, ldir = path[-1]
            dx, dy = CD[ldir]
            rx, ry = lt % m.W + dx, lt // m.W + dy
            if m.inb(rx, ry):
                rcv = m.idx(rx, ry)
                if m.bk[rcv] == K_CONV and m.bt[rcv] == T_OWN:
                    load, inl = m.loads()
                    i = inl.get(rcv)
                    if i is not None and load.get(i, 0) >= LINE_CAP:
                        job["refull"] = job.get("refull", 0) + 1
                        job["path"] = None
                        self.mark(ct, "ECON.full", m.xy(rcv), load.get(i, 0))
                        return (o, J_ORE)
        if not path:
            if out:
                if job.get("nochain"):
                    self.ban[("ore", o)] = r + 30   # no chain round the danger: no harvester to stand unlinked
                    self.mark(ct, "ECON.nopath", m.xy(o))
                    self.job = None
                    return (o, J_ORE)
                return None
            if not self.linked(o) and job.get("verify", 0) < 3:
                job["verify"] = job.get("verify", 0) + 1
                job["path"] = None
                self.mark(ct, "ECON.relink", m.xy(o))
                return (o, J_ORE)
            self.mark(ct, "ECON.linked", m.xy(o))
            self.job = None
            return (o, J_ORE)
        t, d = path[end]
        if m.spike_danger(t):
            job["path"] = None
            return (o, J_ORE)
        q = m.pos(t)
        if self.adjacent(here, t):
            # no defence share while no harvester of ours feeds the core: the passive 2.5 a round is all we get, and
            # the counter-sentinel share kept it at 36-55 Ti for 100 rounds while two healers spent it, one
            # conveyor short of the first line (server v133 vs TF tjorn B r16-r134: 0 Ti collected by r154)
            # ... unless our core is sealed (defense.threat_list, self.unseal): no line reaches it until the wall goes, so
            # the stock is kept for the spike beside the wall (reserve with spike_need; server v137 Merch hallands A
            # r130-r1000 and local puppet mt137_hallands_A: 114 conveyors built while sealed, 190 Ti collected)
            # ... and not for the conveyor that links a standing harvester of ours to the core (the last one of the
            # path): it pays back at once (10 Ti every 4 rounds, docs/florent-docs.md 1219) and so brings the side spike's
            # price sooner than waiting for it does. Server v140 Merch hallands B r42-r46: the builder by (26,26) held a
            # 7 Ti conveyor for the 48 Ti spike price five rounds while that line was dead (user ruling 2026-12-04 16:2x H6)
            last = len(path) == 1 and m.bk[o] == K_HARV and m.bt[o] == T_OWN
            keep = self.reserve(ct, r, econ=True) if (self.earning() or self.unseal) and not last else 0
            if ct.get_global_resources() < ct.get_conveyor_cost() + keep:
                return (o, J_ORE)    # destroy only when the new conveyor goes in this turn: else s_repair puts the old
                # one back next round and we pay again (local sognefjord B v75: one tile built 226 times from r96)
            if m.bt[t] == T_OWN and m.bk[t] in (K_MINE, K_CONV, K_SPIKE, K_BAR) and ct.can_destroy(q):
                if m.bk[t] in (K_SPIKE, K_BAR):
                    self.mark(ct, "ECON.clear", m.xy(t), "k=%d" % m.bk[t])
                ct.destroy(q)
            if ct.can_build_conveyor(q, CARD[d]):
                ct.build_conveyor(q, CARD[d])
                m.net[t] = d
                path.pop(end)
                if out:
                    job["t0"] = r                 # progress: the 60-round limit counts from the last conveyor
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

    def loops(self, path):
        """The arrows from the next chain tile (planned directions on the tiles still to build, remembered ones on our
        other conveyors) come back to a tile already passed instead of reaching the core or a gap. Server r130c5 aland
        A r534: after TF spikes cut our line at x=5, we laid (6,16),(6,17) south into (6,18) facing north; harvesters
        (5,24),(5,25),(6,26),(7,24) cut r536-r892 (~2.9k Ti); 464 loop samples over 70 v130 games."""
        m = self.mem
        W = m.W
        plan = {u: dd for u, dd in path}
        foot = set(m.core_tiles(m.core)) if m.core is not None else set()
        u = path[0][0]
        seen = {u}
        dd = path[0][1]
        for _ in range(300):
            dx, dy = CD[dd]
            x, y = u % W + dx, u // W + dy
            if not m.inb(x, y):
                return False
            u = y * W + x
            if u in foot:
                return False
            if u in seen:
                return True
            seen.add(u)
            if u in plan:
                dd = plan[u]
            elif m.bk[u] == K_CONV and m.bt[u] == T_OWN:
                dd = m.bdir[u] - 1 if m.bdir[u] else m.net.get(u, -1)
                if dd < 0:
                    return False
            else:
                return False
        return False

    def earning(self):
        """Some Ti harvester of ours feeds the core (beside it, or beside a conveyor that reaches it). With none, the
        price of a spike is not kept back from the line that brings income back (reserve(spike=True)): the spike
        answer spends titanium as soon as it reaches a spike's price, so a line waiting for spike price + conveyor
        never gets it. Server v130 vs Clankers aland (we B): 5-7 harvesters and no line into the core from r100 to
        r1000 (empty tiles at the line ends, our Ti 20-31), 550 collected at r100 and 730 at r1000, against 22,600."""
        m = self.mem
        if getattr(self, "_earn_r", -1) == m.round:
            return self._earn
        conn = m.connected()
        foot = set(m.core_tiles(m.core)) if m.core is not None else set()
        ok = False
        for h in m.harv:
            if h in m.broken or m.env[h] != E_TI or not (m.bk[h] == K_HARV and m.bt[h] == T_OWN):
                continue
            if any(v in conn or v in foot for v, d in m.nb4(h)):
                ok = True
                break
        self._earn, self._earn_r = ok, m.round
        return ok

    def cut_only(self):
        """Some lost conveyor of ours (m.broken kind "c", latest 8) has a standing harvester of ours upstream (carried):
        putting it back restores income. The line is cut, not dead."""
        m = self.mem
        if getattr(self, "_cut_r", -1) == m.round:
            return self._cut
        ok = False
        n = 0
        for i, v in sorted(m.broken.items(), key=lambda kv: -kv[1][2]):
            if v[0] != "c":
                continue
            n += 1
            if n > 8:
                break
            if self.carried(i):
                ok = True
                break
        self._cut, self._cut_r = ok, m.round
        return ok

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

    def plan_chain(self, ct, job):
        m = self.mem
        o = job["o"]
        expo = nav.expose_ctx(m, ct.get_harvester_cost(), ct.get_conveyor_cost())   # ECON.expose (nav.expose_ctx)
        field = nav.chain_field(m, 40, self.danger, lines=not job.get("own"), expo=expo)
        L, start = nav.ore_cost(m, field, o)
        if start is None or L >= nav.INF:
            job["path"] = []
            job["nochain"] = L >= nav.INF
            return
        path = nav.chain_path(m, field, start)
        # A chain that would close a free core inlet off from all ore (nav.seals) goes to the core instead when that
        # chain closes none. When that one seals too, an ore whose harvester is not built yet is left (ban "seal") and
        # pick_ore takes the next; the sealing chain is built only once no ore with a non-sealing route is left
        # (job "seal_ok"), or for a standing harvester (its stacks are paid for). A closed inlet is closed to r1000:
        # health check 2026-12-04 (experiments/2026-12-04-health/results.txt 1): b076 A ECON.seal r16-r194 with the
        # chain built anyway, 5 of 8 inlets sealed, 14.8 Ti a round at r200; gotland A 6 sealed, 20 a round all game.
        if not job.get("own") and nav.seals(m, path, o):
            ofield = nav.chain_field(m, 40, self.danger, lines=False, expo=expo)
            L2, s2 = nav.ore_cost(m, ofield, o)
            if L2 < nav.INF and (s2 is None or not nav.seals(m, nav.chain_path(m, ofield, s2), o)):
                path = nav.chain_path(m, ofield, s2) if s2 is not None else []
                self.mark(ct, "ECON.unseal", m.xy(o), "L=%d" % L2)
            elif not job.get("h") and not job.get("seal_ok"):
                self.ban[("seal", o)] = m.round + 80   # looked at again as lines change (drop's 80)
                self.mark(ct, "ECON.sealskip", m.xy(o))
                job["path"] = []
                job["sealskip"] = True
                return
            else:
                self.mark(ct, "ECON.seal", m.xy(o))
        if not job.get("own") and path:
            # E1 (user 2026-12-04 19:5x "입구 나눠 잇기"): a chain that joins a line of ours already in an enemy spike's
            # reach shares that line's cut - one spike then freezes both. Such a chain goes to the core on its own
            # inlet instead (the lines=False field), when that route exists. Server v152: our titanium_collected flat
            # r200-r500 in ~10 of 35 games, all losses (enemy spikes on lines / inlets near our core).
            t1, d1 = path[-1]
            rcv = m.idx(t1 % m.W + CD[d1][0], t1 // m.W + CD[d1][1])
            # only while another home builder is there to clear that spike and put the line back (user 20:1x: "스파이크
            # 치우고 다시 세울 빌더가 있으면서 다른 일꾼이 있을때"): this one builds the second inlet, that one the repair.
            # Alone, this builder's work is the repair itself and the shared line comes back with it.
            ec = m.enemy_core_guess()
            n_home = self.board.alive_claims(m.round) - (self.raid_out(m.round, ec)[0] if ec is not None else 0)
            if m.bk[rcv] == K_CONV and m.bt[rcv] == T_OWN and n_home >= 2:
                load, inl = m.loads()
                lid = inl.get(rcv)
                hit = lid is not None and any(m.spike_danger(t) for t, i in inl.items() if i == lid)
                if hit:
                    ofield = nav.chain_field(m, 40, self.danger, lines=False, expo=expo)
                    L2, s2 = nav.ore_cost(m, ofield, o)
                    if s2 is not None and L2 < nav.INF:
                        p2 = nav.chain_path(m, ofield, s2)
                        if p2 and not nav.seals(m, p2, o):
                            path = p2
                            self.mark(ct, "ECON.split", m.xy(o), "L=%d" % L2, "from=%d,%d" % m.xy(rcv))
        if expo is not None and path:
            t1, d1 = path[-1]                  # the receiver the chain joins: its line shares nothing with itself
            rcv = m.idx(t1 % m.W + CD[d1][0], t1 // m.W + CD[d1][1])
            plid = m.loads()[1].get(rcv) if m.bk[rcv] == K_CONV else ("new",)
            xt = sum(nav.expose_ti(m, expo, t, False, plid) for t, d in path)
            if xt > 0:
                self.mark(ct, "ECON.expose", m.xy(o), "chain", "ti=%d" % xt, "n=%d" % len(path))
        job["path"] = path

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
        best, bsc, bL = None, None, 0
        ec = m.enemy_core_guess()
        # An own harvester with no path to the core for 10+ rounds (track_orphans) gets a new chain around the danger
        # (chain_field avoids it; it reuses our dead line tiles). Without this nothing relinks a standing harvester:
        # v16 on the server lost all income in 37% of rounds after r100 against 0-2% for the top teams, with
        # harvesters alive (experiments/2026-12-03-v16/cut_recovery.py, cut_where.py). It was asked only while a seen
        # gap (m.broken) waited 20+ rounds or under a spike; a gap no builder of ours saw never opened it: v130/v133
        # top-5 70 games, 10,080 / 8,847 harvester samples (4 rounds) cut off against 2,986 / 2,495 for the
        # opponents; vs TF median 92 rounds to relink, far (6+ tiles) harvesters linked 23-63% of the time, TF's
        # 99-100% (scratchpad tfan/why.py, latency.py).
        orphans = []
        unl = getattr(self, "unl", {})
        for o in m.order(unl):
            r0 = unl[o]
            if r - r0 >= 10 and m.bk[o] == K_HARV and m.bt[o] == T_OWN and o not in claimed and \
                    self.ban.get(("ore", o), -1) <= r and not m.spike_danger(o) and not self.linked(o):
                orphans.append(o)
        for o in m.ore:
            if m.bk[o] != K_NONE or o in claimed or self.ban.get(("ore", o), -1) > r:
                continue
            if m.spike_danger(o) or m.fire_line(o):
                continue
            if m.env[o] == E_VOLT and self.race():
                continue                      # race map: Voltium only buys ammo, the harvester only raises the scale
            if m.env[o] == E_VOLT and any(m.bt[v] == T_ENEMY and m.bk[v] in (K_CONV, K_SPLIT) for v, _ in m.nb4(o)):
                continue                      # a harvester feeds any touching conveyor: jazz took 2,130 of our ~4,300
                                              # Voltium on aland v145 (experiments/2026-12-04-voltium)
            if ec is not None and m.ecore is not None:
                if m.core_d2(o, ec) < m.core_d2(o, m.core) * 0.6:
                    continue
            cands.append(o)
        cands = m.order(cands)
        # No ore left and an own Ti harvester whose every line already carries more than LINE_CAP harvesters (a line takes one stack a
        # round, a harvester gives one every 4: 4 fill it, mem.loads): it gets a line of its own to a free core inlet
        # (core tiles only as receivers: joining a line with room filled the lines the pulses used, b123 B seed 1:
        # 0 pulses, 34,399 unspent, 44,250 -> 34,450 collected). Only once s_pulse found no line with room to pulse
        # on (pulse_none): relieving earlier took the inlets and the scale the pulses would use (b077 A 31,220 ->
        # 28,980),
        # its stacks go to the line that has room (R-HAR-02 round robin), and that line takes the pulses (s_pulse wants
        # a line with room). b083 seed 1: 13 harvesters on 2 inlets (loads 9 and 7), 5 inlets free, 20 Ti/round
        # collected before and during a 200-pulse burst, 11,611 Ti unspent, 18,810 vs 19,750 collected; varanger
        # loads 3-11, 34,279 unspent; rob sweep: 7 of 23 tiebreak losses with 2,000+ Ti unspent.
        # ... and, without waiting for pulse_none, when ore is left but no chain reaches any of it (ore_cost 'inf': our
        # own lines wall in the core sides): no new harvester can take those inlets either. Server varanger r200:
        # 14 harvesters on 3 inlets, 39 Ti a round against 67.5 for Coreflood on 7, 28k unspent at r800
        # (experiments/2026-12-04-weak/race.txt, chains_varanger.txt). Over LINE_CAP a line only queues stacks.
        expo = nav.expose_ctx(m, ct.get_harvester_cost(), ct.get_conveyor_cost()) if cands else None
        field = nav.chain_field(m, 40, self.danger, expo=expo) if (cands or orphans) else None
        ccost = {}
        for o in cands:
            ccost[o] = nav.ore_cost(m, field, o)[0]
        reach = any(L < nav.INF for L in ccost.values())
        crowded = []
        if not reach and not orphans and getattr(self, "relieve_r", -1) <= r and \
                (cands or r - getattr(self, "pulse_none", -99) <= 3):
            conn = m.connected()
            load, inlet = m.loads()
            for o in m.order(m.harv):
                if m.env[o] != E_TI or m.bk[o] != K_HARV or m.bt[o] != T_OWN or o in claimed or o in m.broken:
                    continue
                if self.ban.get(("ore", o), -1) > r or m.spike_danger(o):
                    continue
                lds = [load.get(inlet.get(v), 0) for v, d in m.nb4(o) if v in conn]
                if lds and min(lds) > LINE_CAP:
                    crowded.append(o)
        # a line over LINE_CAP is split (reaim) whenever one is found, not only while ore is left or no pulse site is
        # (health check 2026-12-04 inari B: no ore left, a pulse site on the one line with room, so neither ran)
        if not reach and not orphans and not crowded and getattr(self, "relieve_r", -1) > r:
            return None
        ofield = nav.chain_field(m, 40, self.danger, lines=False) if crowded else None
        for o in crowded:
            L, start = nav.ore_cost(m, ofield, o)
            if L >= nav.INF or start is None:
                continue
            sc = 3 * L + m.man(here, o)
            if bsc is None or sc < bsc:
                best, bsc, bL = o, sc, L
        if best is not None:
            self.mark(ct, "ECON.relieve", m.xy(best), "L=%d" % bL)
            return {"k": "ore", "o": best, "h": True, "path": None, "t0": r, "L": bL, "own": True}
        if crowded or (not orphans and getattr(self, "relieve_r", -1) <= r):
            # a line over LINE_CAP only queues stacks: it is split before more ore is taken (a new harvester adds 2.5
            # Ti a round at most and raises every price 5%; a turned conveyor moves up to LINE_CAP harvesters' stacks)
            job = self.reaim(ct, r, ofield, claimed)
            if job is not None:
                return job
            self.relieve_r = r + 20           # no free inlet within reach: look again later (chain_field is not cheap)
        best, bsc, bL = None, None, 0
        for o in orphans:                     # the harvester is paid for: the shortest relink comes first
            L, start = nav.ore_cost(m, field, o)
            if L >= nav.INF or start is None:
                self.ban[("ore", o)] = r + 30  # no chain within reach now: chain_field is not cheap
                self.mark(ct, "ECON.orphan_far", m.xy(o))
                continue
            sc = 3 * L + m.man(here, o)
            if bsc is None or sc < bsc:
                best, bsc, bL = o, sc, L
        if best is not None:
            self.mark(ct, "ECON.reroute", m.xy(best), "L=%d" % bL)
            return {"k": "ore", "o": best, "h": True, "path": None, "t0": r, "L": bL, "re": True}
        # a Voltium harvester with no path to the core delivers nothing: it does not count against volt_need (its
        # relink is the orphan step above). Server v147 Coreflood B samso: one Voltium harvester (15,15) from r26,
        # 30 Voltium collected in the game, 0 sentinels (results.txt 2)
        nvolt = sum(1 for h in m.harv if m.env[h] == E_VOLT and h not in m.broken and self.linked(h))
        nti = sum(1 for h in m.harv if m.env[h] == E_TI and h not in m.broken)
        self.ammo_stock = ct.get_global_ammo() + 2 * ct.get_global_voltium()
        vneed = self.volt_need()
        vf = getattr(self, "vflow", None)
        vflow = self.phase == SIEGE and vf is not None and vf[0] > 0 and nvolt < min(vneed, vf[1])
        # Voltium first once the Ti-first rule is met (3 Ti harvesters) and no Voltium harvester feeds the core: ammo
        # is the only answer that outruns a sentinel wave. An enemy sentinel has SENTINEL_MAX_HP 40; ours kills it in
        # ceil(40 / SENTINEL_DAMAGE 18) = 3 shots = COUNTER_AMMO 30 ammo, a gunner in ceil(40 / 7) = 6 shots = 24
        # ammo, while builders do 2 a hit (20 hits) and a spike 12 every 4 rounds. One Voltium harvester gives a
        # stack (10) every 4 rounds = 5 ammo a round, i.e. one sentinel kill every 6 rounds. Local v16 vs v75
        # (bank/dev, 75 games with enemy sentinels by our core): ammo >= 30 when the first one stood -> 17 of 35 won,
        # under 30 -> 7 of 40; in the lost ones median 5 sentinels, our ammo 0, and no Voltium harvester ever in most
        # (our Voltium 10+ steps away lost to nearer Ti every pick). Not on race maps (no enemy reaches us).
        if nti >= 3 and not self.race() and not any(m.env[h] == E_VOLT and h not in m.broken for h in m.harv):
            vflow = True
        best, bsc, bL = None, None, 0
        # ore left by plan_chain because every route to it closes a free inlet (ban "seal") comes only after the rest
        sealed = {o for o in cands if self.ban.get(("seal", o), -1) > r}
        b0, bxo = None, 0.0
        # ECON.nopay (H11', experiments/2026-12-04-ideas/batch9.md): a new Ti line is started only if what it collects
        # by r1000 pays its price better than the same Ti spent on pulses. G = 2.5 a round (10 per 4) from the first
        # stack (walk + L + 4 rounds) x 0.9 (9% of the sites never delivered, batch9 3-1). C = harvester + L conveyors
        # at today's prices + the scale they add (5% + 1% L) on what is built after: on pulse maps (race, or the core
        # asks for pulses) one harvester price a round to r1000 (Bf = 20 x rounds left, a model). A pulse turns one
        # harvester price into one stack (10): skip when G < C x 10 / hc. Only removes candidates, never reorders.
        hc = ct.get_harvester_cost()
        cc = ct.get_conveyor_cost()
        bf = 20.0 * (1000 - r) if (self.race() or self.pulse_need) else 0.0
        for o in cands:
            L = ccost[o]
            if L >= nav.INF:
                continue
            if m.env[o] == E_TI:
                g = 2.5 * (1000 - r - (m.man(here, o) + L + 4)) * 0.9
                c = hc + cc * L + (0.05 + 0.01 * L) * bf
                if g * hc < c * 10:
                    self.ban[("ore", o)] = r + 50
                    self.mark(ct, "ECON.nopay", m.xy(o), "L=%d" % L, "G=%d" % g, "C=%d" % c, "hc=%d" % hc)
                    continue
            # Titanium first: until 3 Ti harvesters stand, Voltium (ammo only, usually mid-map) gets no bonus. Server
            # 2026-12-03 (scratchpad knife/first_hv.txt, voltguard.txt): v16's first harvester was Voltium in 6/6
            # fano and 5/6 tjorn games (r5-r7), spiked within 15 rounds in 83% / 60%, first Ti harvester r44 on fano;
            # top teams build Ti first (median r7-r17), and the one that goes Voltium first on fano (TF) has 2 own
            # spikes beside it (18% spiked).
            # With no Ti harvester yet the first one is Ti whenever one is within ~13 more conveyors, and before r40
            # Voltium waits: local heimaey A v75 built its first two on Voltium (9,2)/(10,2) beside Ti (9,1)/(10,1),
            # out of sight when it picked, and collected 0 Ti in 503 rounds (core lost).
            if nti == 0 and r < 40 and m.env[o] == E_VOLT:
                continue                      # the Ti may be just out of sight (heimaey: picked at r4 from (5,4))
            # Voltium buys only ammo, adds nothing to the titanium tiebreak, and each harvester raises every price 5%:
            # no more Voltium harvesters than our ammo turrets burn (volt_need)
            if m.env[o] == E_VOLT and nvolt >= vneed:
                continue
            vpen = 40 if nti == 0 else 12 if nti < 3 else -6
            sc = 3 * L + m.man(here, o) + m.core_cheb(o, m.core) + (vpen if m.env[o] == E_VOLT else 0)
            if ec is not None and m.core_d2(o, ec) < m.core_d2(o, m.core):
                sc += 8
            # ECON.expose (nav.expose_ctx): a harvester beside our standing pieces shares spike sites with them; one
            # enemy spike there kills both (samso B r48: (17,16) and (18,16)). The expected Ti killed beyond one piece,
            # in this score's conveyor units (3 a conveyor; a conveyor step = its price + RATE, nav.expose_ctx)
            xo = 0.0
            if expo is not None:
                lid = ("new",)
                for v, d in m.nb4(o):
                    if v in m.connected() and m.loads()[1].get(v) is not None:
                        lid = m.loads()[1][v]
                        break
                xo = nav.expose_ti(m, expo, o, True, lid)
                # ... and beside ore another builder claimed and has not built yet (samso B r15 / r16: (17,16) and
                # (18,16) picked by two builders in two rounds)
                for c in claimed:
                    xo += nav.expose_pair(m, expo, o, c)
            sc0 = sc
            sc += 3 * xo / expo["step"] if xo else 0
            # short of the Voltium flow that beats the enemy core's heal (volt_need, ECON.vflow): Voltium first
            key0 = (o in sealed, not (vflow and m.env[o] == E_VOLT), sc0)
            sc = (o in sealed, not (vflow and m.env[o] == E_VOLT), sc)
            if bsc is None or sc < bsc:
                best, bsc, bL, bxo = o, sc, L, xo
            if b0 is None or key0 < b0[0]:
                b0 = (key0, o, xo)
        if best is None:
            return None
        if b0 is not None and b0[1] != best:
            self.mark(ct, "ECON.expose", m.xy(best), "over", m.xy(b0[1]), "ti=%d/%d" % (bxo, b0[2]))
        seal_ok = best in sealed
        self.mark(ct, "ECON.pick", m.xy(best), "L=%d" % bL, "sc=%d" % bsc[2], "seal" if seal_ok else "",
                  "vflow" if vflow and m.env[best] == E_VOLT else "")
        return {"k": "ore", "o": best, "h": False, "path": None, "t0": r, "L": bL, "seal_ok": seal_ok}

    def reaim(self, ct, r, ofield, claimed):
        """A conveyor of a line over LINE_CAP is turned into a new chain, and the harvesters upstream of it go with it,
        to the receiver where they move the most stacks: a free core tile or a line with room (nav.chain_field with
        lines; ofield is not used). Gain = min(n - up, LINE_CAP) + min(t + up, LINE_CAP) - min(n, LINE_CAP)
        - min(t, LINE_CAP) for a line of n harvesters, up of them upstream, onto a receiver line of t (0 at the core);
        then the least loaded receiver, then the shortest chain; none that would close a free inlet (nav.seals).
        Local gotland A v75 r300 (h89/dbg_got_A.r26): 12 harvesters on 2 inlets (6 + 6), 20 Ti a round, x=6 run
        (6,3)-(6,5) north into line 1 at (6,2) beside free inlet (4,3). Health check 2026-12-04 inari B r400: one
        inlet 13.5 harvesters, others 8/5/5/4.5/1, income ~55 against 70 capacity: the receiver was a free core tile
        only, never the line with 1."""
        m = self.mem
        W = m.W
        conn = m.connected()
        load, inlet = m.loads()
        over = {i for i, n in load.items() if n > LINE_CAP}
        if not over:
            return None
        field = nav.chain_field(m, 40, self.danger)
        dist = field[0]
        feed = {}                             # conveyor -> conveyors whose arrow points into it
        for t in conn:
            d = m.bdir[t] - 1 if m.bdir[t] else m.net.get(t, 0)
            dx, dy = CD[d]
            nt = (t // W + dy) * W + (t % W + dx)
            feed.setdefault(nt, []).append(t)
        cand = []
        for c in m.order(conn):
            i = inlet.get(c)
            if i not in over or c == i or c in m.broken or m.bk[c] != K_CONV or m.bt[c] != T_OWN:
                continue
            outs = []
            for v, d in m.nb4(c):
                if v not in dist:
                    continue
                if dist[v] == 0:
                    if not (m.bk[v] == K_CORE or (m.bk[v] == K_CONV and inlet.get(v) not in (None, i))):
                        continue
                    path, rec = [], v
                else:
                    path = nav.chain_path(m, field, v)
                    if not path:
                        continue
                    lt, ld = path[-1]
                    dx, dy = CD[ld]
                    rec = (lt // W + dy) * W + (lt % W + dx)
                ri = None if m.bk[rec] == K_CORE else inlet.get(rec)
                if ri == i or (ri is None and m.bk[rec] != K_CORE):
                    continue
                outs.append((v, d, path, 0 if ri is None else load.get(ri, 0)))
            if not outs:
                continue
            sub, st = {c}, [c]
            while st:
                for u in feed.get(st.pop(), ()):
                    if u not in sub:
                        sub.add(u)
                        st.append(u)
            hs = {h for u in sub for h, _ in m.nb4(u) if h in m.harv and h not in m.broken and m.bk[h] == K_HARV}
            up = len(hs)
            if not hs:
                continue
            o = min(hs)
            if o in claimed:
                continue
            n = load[i]
            for v, d, path, t in outs:
                gain = min(n - up, LINE_CAP) + min(t + up, LINE_CAP) - min(n, LINE_CAP) - min(t, LINE_CAP)
                if gain > 0:
                    cand.append((-gain, t, len(path), len(cand), c, d, o, path))
        cand.sort()
        for g, t, L, _, c, d, o, path in cand:   # the seal test floods the map: only until one passes
            if nav.seals(m, path, o):
                continue
            self.mark(ct, "ECON.reaim", m.xy(c), "gain=%d" % -g, "to=%d" % t, "L=%d" % (L + 1))
            return {"k": "ore", "o": o, "h": True, "t0": r, "L": L + 1, "own": True, "reaim": c,
                    "path": path[::-1] + [(c, d)]}
        return None

    def note_heal(self, ct, r):
        """SIEGE, every turn the enemy core is in sight: its healers, in builders' worth of HEAL_AMOUNT a round (a
        builder heals one orthogonally adjacent tile once a round, docs/florent-docs.md heal). Two readings, the larger
        kept for this SIEGE period: (a) enemy builders on or orthogonally beside a core tile now; (b) the core's HP rise
        since the last sight, a round's worth (a rise is heal minus our damage, so this reads low while we hit it).
        Server v147 Fable B fano r118-r176: the core gained 40 every 2 rounds with no shot of ours = 20 a round = 5
        builders (experiments/2026-12-04-v147diag/siege.py)."""
        m = self.mem
        hb = getattr(self, "hb", None)
        if hb is None or hb[0] != self.since or self.phase != SIEGE:
            hb = self.hb = (self.since, 0)
        ec = m.ecore
        if self.phase != SIEGE or ec is None:
            return
        foot = [t for t in m.core_tiles(ec) if m.bk[t] == K_CORE and m.bt[t] == T_ENEMY]
        bid = next((m.bid[t] for t in foot if t in m.bid), None)
        if bid is None:
            return                            # not in sight this turn
        reach = set(foot)
        for t in foot:
            reach.update(v for v, _ in m.nb4(t))
        n = sum(1 for i in m.ebot if i in reach)
        try:
            hp = ct.get_hp(bid)
        except Exception:
            return
        prev = getattr(self, "ecore_hp", None)   # not self.ehp: defense.py keeps its own dict there
        meas = 0
        if prev is not None and prev[2] == self.since and hp > prev[1] and r > prev[0]:
            meas = -(-(hp - prev[1]) // ((r - prev[0]) * GameConstants.HEAL_AMOUNT))
        self.ecore_hp = (r, hp, self.since)
        self.hb = (self.since, max(hb[1], n, meas))

    def heal_word(self):
        """The enemy core's healers this builder has seen in this SIEGE period (note_heal), for its claim word."""
        hb = getattr(self, "hb", None)
        return min(31, hb[1]) if hb is not None and hb[0] == self.since else 0

    def volt_need(self):
        """Voltium harvesters worth having: what our standing ammo turrets burn, at least one off race maps (the ammo
        for one sentinel counter, defense). A harvester gives 10 Voltium every 4 rounds (R-HAR-02) = 5 ammo a round
        (convert_ammo: 2 per Voltium); a sentinel spends SENTINEL_AMMO_COST 10 per shot every 2 rounds = 5 a round, a
        gunner GUNNER_AMMO_COST 4 a round. Top teams that build sentinels keep 1 Voltium harvester alive in 58 of 93
        games, 2 in 30; we ran 3+ in 38 of 69 and ended with 1,000-1,800 ammo unspent
        (experiments/2026-12-04-voltium, user 2026-12-04 17:2x)."""
        m = self.mem
        sent = GameConstants.SENTINEL_AMMO_COST // 2
        burn = 0
        for i in range(len(m.bk)):
            if m.bt[i] == T_OWN and m.bk[i] in (K_SENT, K_GUN):
                burn += sent if m.bk[i] == K_SENT else GameConstants.GUNNER_AMMO_COST
        # each enemy ammo turret we know of is answered by one of our sentinels (defense.counter_sentinel): count its
        # burn ahead, since a harvester takes rounds to deliver (local senja A vs v75: capped at 1 Voltium harvester
        # before our first sentinel, the sentinel fight ran dry and the core fell at r296; old rule won at r1000)
        eamm = sum(1 for i, (k, _) in m.eturret.items() if k in (K_SENT, K_GUN) and m.bt[i] == T_ENEMY)
        burn += sent * eamm
        # siege sentinels committed in this SIEGE period count while the siege goes on, standing or not: a dead one is
        # rebuilt (siege_pick) and needs the same ammo. Server v147 Fable B fano: 4 siege sentinels died r139-r180,
        # need fell to 1 harvester for the standing ones, the siege ran dry with the enemy core at 56 HP; v146 kept 2-3
        # Voltium harvesters and killed the core at r346 (experiments/2026-12-04-v147diag/results.txt 1). Committed =
        # the most of ours this builder has seen on the siege lines in this period, at least one per builder flagged
        # on siege work (claim bit 26: its work is a sentinel)
        ec = m.enemy_core_guess() if self.phase == SIEGE else None
        if ec is not None:
            stand = sum(1 for t in self.siege_tiles(ec) if m.bk[t] == K_SENT and m.bt[t] == T_OWN)
            hw = getattr(self, "siege_hw", None)
            if hw is None or hw[0] != self.since:
                hw = (self.since, 0)
            hw = self.siege_hw = (self.since, max(hw[1], stand))
            flags = self.board.siege_flags(m.round)
            if flags:
                burn += sent * max(0, max(hw[1], flags) - stand)
            # flow beats heal: the siege kills only if our sustained fire outruns the enemy builders' heals, n sentinels
            # doing SENTINEL_DAMAGE every SENTINEL_FIRE_COOLDOWN rounds against HEAL_AMOUNT per healer a round. The
            # smallest such n: SENTINEL_DAMAGE * n > HEAL_AMOUNT * healers * SENTINEL_FIRE_COOLDOWN. A harvester's
            # ammo (per, below) feeds exactly one sentinel's fire (sent), so n sentinels want n harvesters' worth.
            # Capped at the sentinels standing or committed plus the next one (siege_pick builds it from the surplus
            # with 30 ammo in hand) and at the Voltium ore we know. Server v147 Fable B fano: 5 healers (+20 a round)
            # against 1 Voltium harvester (9 damage a round): the core went 56 -> 500 r123-r171 and our siege died;
            # v146 with 3 Voltium harvesters killed it at r346 (user 2026-12-04 18:1x: Voltium counts only when spent)
            vhb = getattr(self, "vhb", None)
            if vhb is None or vhb[0] != self.since:
                vhb, self.vflow = (self.since, 0), None
            heal = max(vhb[1], self.board.siege_heal(m.round), self.heal_word())
            self.vhb = (self.since, heal)
            if heal:
                G = GameConstants
                nf = G.HEAL_AMOUNT * heal * G.SENTINEL_FIRE_COOLDOWN // G.SENTINEL_DAMAGE + 1
                vore = sum(1 for o in m.ore if m.env[o] == E_VOLT)
                nv = min(nf, max(hw[1], flags, stand) + 1, vore)
                burn = max(burn, sent * nv)
                last = getattr(self, "vflow", None)
                if last != (heal, nv):
                    self.vflow = (heal, nv)
                    self.mark(self._ct, "ECON.vflow", "heal=%d" % heal, "nf=%d" % nf, "n=%d" % nv,
                              "stand=%d" % stand, "flags=%d" % flags)
        per = 2 * GameConstants.STACK_SIZE // 4   # ammo a round from one Voltium harvester (a stack every 4 rounds)
        need = max(1, -(-burn // per))
        # until the stock holds one counter-sentinel kill per known enemy ammo turret (at least one), a second
        # harvester fills it twice as fast and survives the loss of the first (top teams lose 27-35% of their
        # harvesters). Local senja B vs v75: the second, free (L=0) Voltium refused at r54 went to an 18-conveyor Ti
        # chain and the core fell at r197; the old two-harvester rule won by 21,070 to 980.
        # The stock is counted net of the COUNTER_AMMO that turret._keep holds back once an enemy has been at our home
        # (stance contact): that ammo is the reserve, not stock for the siege. Server v147 Fable B fano: ammo pinned
        # at 30 (the kept reserve) + Voltium made the stock 50 >= 30, the second harvester was dropped and the siege
        # ran dry (results.txt 1)
        reserve = COUNTER_AMMO if self.contact else 0
        if self.ammo_stock - reserve < COUNTER_AMMO * max(1, eamm):
            need = max(need, 2)
        return need

    def track_orphans(self, r):
        """Every 5 rounds (builder.turn): own harvesters in memory with no path to the core, from the round first
        found so (self.unl, read by pick_ore)."""
        m = self.mem
        unl = getattr(self, "unl", None)
        if unl is None:
            unl = self.unl = {}
        for h in m.harv:
            if m.bk[h] == K_HARV and m.bt[h] == T_OWN and not self.linked(h):
                if h not in unl:
                    unl[h] = r
            else:
                unl.pop(h, None)

    def s_retire(self, ct, r):
        """Nothing to do for 30 rounds where no enemy can reach us (an uncrossable pit) or late in the game: the builder
        leaves (self_destruct takes its +20% off the cost scale at once, R-SCALE-06), so pulses and repairs cost less.
        Two builders always stay."""
        island = self.race()
        if self.idle_n < (RACE_IDLE if island else 30):
            return False
        if not (island or r >= RETIRE_R):
            return False
        keep = RACE_KEEP if island else RETIRE_KEEP
        if self.board.alive_claims(r) <= keep or self.home or self.heal_need:
            return False
        if island and not self.lower_alive(r):
            return False                      # the lowest live slot always stays (two may leave in the same round)
        self.mark(ct, "RETIRE", "idle=%d" % self.idle_n)
        ct.self_destruct()
        return True

    # ================================================================ ore hints (comms.hint_grid)
    def ore_hint(self, ct, r):
        """Every turn: note the hint cells the others put in their claim words, and return the one this builder puts in
        its own: a cell with an ore it knows and does not take (what pick_ore would take: free, unclaimed, out of spike
        and fire reach, not on the enemy side), Ti first, a different cell each round. A builder sees ore only in its
        own sight: local tjorn A vs v75, a builder born r81 knew 0 ore until r97 and first picked at r107; dovre A,
        108 of 260 builder-turns with nothing to pick came while another builder knew 4+ more ores; server, 35
        own-half ores in the clear never harvested by r300 (expan analysis 2026-12-04)."""
        m = self.mem
        W, H = m.W, m.H
        seen = getattr(self, "hseen", None)
        if seen is None:
            seen = self.hseen = {}
        for c in self.board.hints(r, 2, self.slot):
            seen[c] = r
        if m.core is None:
            return 0
        if r % 4 == 0 or getattr(self, "hcells", None) is None:
            mine = self.job["o"] if (self.job is not None and self.job.get("k") == "ore") else -1
            claimed = set()
            for (x, y, j) in self.board.claims(r, 3, self.slot):
                if j == J_ORE and m.inb(x, y):
                    claimed.add(m.idx(x, y))
            ec = m.enemy_core_guess()
            ti, vo = set(), set()
            for o in m.ore:
                if o == mine or m.bk[o] != K_NONE or o in claimed or self.ban.get(("ore", o), -1) > r:
                    continue
                if m.spike_danger(o) or m.fire_line(o):
                    continue
                if ec is not None and m.core_d2(o, ec) < m.core_d2(o, m.core):
                    continue
                (ti if m.env[o] == E_TI else vo).add(comms.hint_code(W, H, o))
            self.hcells = sorted(ti or vo)
        cells = self.hcells
        return cells[r % len(cells)] if cells else 0

    def chase_hint(self, ct, r):
        """pick_ore found nothing: walk to the nearest hint cell (ore_hint) that still has tiles this builder has not
        seen, before scouting or pulsing (a seen ore beats an unseen half: s_scout). Once the cell is in sight its ore is
        in mem.ore and pick_ore decides. The cell is kept until it is cleared (re-choosing the nearest each round swapped
        three cells for 50 rounds, local dovre A v75 r67-116, builder stuck near (9,6)); one not cleared in 30 rounds is
        given up for 60. Not in the opening (r < 60): chasing from r3 sent the opening builders after each other's ore
        instead of sight of new ground, Ti harvesters at r100 54 -> 44 over 12 local games (scratchpad agG)."""
        m = self.mem
        if r < 60 or r >= 800 or m.core is None or not getattr(self, "hseen", None):
            return False
        W, H = m.W, m.H
        here = self.me(ct)
        dead = getattr(self, "hdead", None)
        if dead is None:
            dead = self.hdead = {}
        ec = m.enemy_core_guess()

        def open_tiles(c):
            """Unseen tiles of cell c worth walking to, or None."""
            if dead.get(c, -1) > r:
                return None
            tiles = comms.hint_tiles(W, H, c)
            if any(t in m.ore for t in tiles):
                return None                   # the hinted ore is likely one we know and cannot take
            mid = tiles[len(tiles) // 2]
            if ec is not None and m.core_d2(mid, ec) < m.core_d2(mid, m.core):
                return None
            unk = [t for t in tiles if m.env[t] == E_UNK and t not in self.danger]
            return unk or None

        for c, rr in list(self.hseen.items()):
            if r - rr > 60:
                del self.hseen[c]
        ch = getattr(self, "hchase", None)
        unk = open_tiles(ch[0]) if ch is not None and ch[0] in self.hseen else None
        if unk is not None and r - ch[1] > 30:
            dead[ch[0]] = r + 60
            unk = None
        if unk is None:
            ch = self.hchase = None
            bd = None
            for c in self.hseen:
                u = open_tiles(c)
                if u is None:
                    continue
                d = min(m.man(here, t) for t in u)
                if bd is None or d < bd:
                    ch, bd, unk = (c, r), d, u
            if ch is None:
                return False
            self.hchase = ch
            self.mark(ct, "ECON.hint", m.xy(unk[0]), "cell=%d" % ch[0], "unk=%d" % len(unk))
        if self.go(ct, set(unk)):
            return (min(unk, key=lambda t: m.man(here, t)), 0)
        dead[ch[0]] = r + 40                  # no walk there (walls, pit, bots): local dovre A v75, retried every 10
        # rounds this cost 229 chases from r330 on, none reached
        self.hchase = None
        return False
