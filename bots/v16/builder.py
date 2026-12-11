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

import hop
import log
import nav
import comms
from comms import Board
from const import (CARD, CD, D8, DEFEND, N_CLAIM, E_EMPTY, E_TI, E_UNK, E_VOID, E_VOLT, E_WALL, J_DEF, J_FIX, J_HEAL, J_PULSE, J_MINE, J_ORE, J_SIEGE,
                   K_BAR, K_CONV, K_CORE, K_GUN, K_HARV, K_LAU, K_MINE, K_NONE, K_SENT, K_SPIKE, K_SPLIT, OPEN, RACE, SIEGE,
                   T_ENEMY, T_NONE, T_OWN, TH_BOT, TH_HARV, TH_LINE, TH_SPIKE, TH_TURRET, TH_WALL)
from mem import Mem
from defense import DefenseMixin
from econ import EconMixin
from raid import RaidMixin
from prune import PruneMixin
from sentry import SentryMixin
from wallsite import WallSiteMixin
from standmine import StandMineMixin
from fcode import Direction, GameConstants

DIR8 = (Direction.NORTH, Direction.NORTHEAST, Direction.EAST, Direction.SOUTHEAST, Direction.SOUTH,
        Direction.SOUTHWEST, Direction.WEST, Direction.NORTHWEST)

GOLDEN = 2.399963
THROW_BAN = 50       # rounds the tiles by an enemy launcher that threw us stay banned (note_throw)
IDLE_HOME = 8        # an idle builder farther than this (Chebyshev) from our core walks back (s_idle)
HOME_POCKET = 6      # the fallback walk holds a builder this close to our core out of danger (go)
MINE_HP = GameConstants.MINE_MAX_HP              # 5: hits to clear a found enemy mine (s_unmine)
HIT_DMG = GameConstants.BUILDER_BOT_ATTACK_DAMAGE  # 2 a hit
HIT_COST = GameConstants.BUILDER_BOT_ATTACK_COST   # 2 Ti a hit
STILL_MAX = 40       # rounds without a move or an action over 16 tiles from the core before a recall (turn)
CPU_LIMIT_US = 9500  # a step starts only when its measured cost fits under this (10 ms a unit-round, docs 874; the rest
#                      is left for the end of the turn: s_idle, the claim word)
CPU_WIN = 4          # a step's cost estimate: the max of its last CPU_WIN measured runs (a cut-off run counts 10 ms)
CPU_SKIP_MAX = 2     # a step skipped this many rounds in a row runs the next round whatever its estimate
CUT_MAX = 64         # longest stretch of cut-short turns (CPU.cut) after a cut-off full turn (2, 4, 8, ... rounds)


class Builder(DefenseMixin, EconMixin, RaidMixin, PruneMixin, SentryMixin, WallSiteMixin, StandMineMixin):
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
        self.sentry = None                # post tile of a sentry builder (sentry.py), None for a mobile one
        self.expl = None
        self.stats = {}
        self.fixed = 0
        self.last_pos = None
        self.idle_n = 0
        self.stuck = 0
        self.tban = {}                    # tile -> round until which walks avoid it and go() drops it as a goal (thrown)
        self.unseal = set()               # enemy buildings sealing our core (defense.threat_list, core d=1 reports)
        self.unstarve = set()             # ... or starving it with an inlet still open (mem.unseal_tiles starved)

    # ================================================================ helpers
    def me(self, ct):
        p = ct.get_position()
        return p.y * self.mem.W + p.x

    def mark(self, ct, tag, *a):
        self.stats[tag] = self.stats.get(tag, 0) + 1
        log.dl(ct, tag, *a)

    def go(self, ct, goals, avoid_danger=True, hop_ti=0, hop_lam=None, cross=False):
        """One step toward the nearest goal. True when a move was made. hop_ti > 0: launcher hops may spend up to that
        much Ti when they reach the goal sooner (hop.route, hop_lam its round price); a hop in progress (mem._hop) is
        carried on first. cross: the goals are safe but the only walk to them crosses an enemy spike's reach, and the
        caller takes that walk (the first step into the reach is not refused; s_healcore)."""
        if not goals:
            return False
        m = self.mem
        if self.tban:
            # a goal by the spot an enemy launcher threw us from is dropped for a while (note_throw)
            goals = {g for g in goals if self.tban.get(g, -1) <= m.round}
            if not goals:
                return False
        here = self.me(ct)
        self.gwant = (m.round, goals)     # the walk s_unmine checks a found enemy mine against (mine_slows)
        if hop_ti > 0 or getattr(m, "_hop", None) is not None:
            if hop.step(ct, m, self.board, here, goals, hop_ti, self.danger if avoid_danger else None, self.mark,
                        hop_lam):
                return True
        # at home (HOME_POCKET of our core) with no safe walk, the fallback walk does not step from a safe tile into
        # danger, except for the builder sent to kill an enemy spike (its side-spike stand): server v130/v133 top-5,
        # builders spawned into a spike pocket by our core walked out into its reach, s_safety stepped them back, and
        # they died there with no action (Merch dovre A, spike (4,0) by core (2,2): shuttles (2,1)-(3,1), deaths
        # r631-r951 every ~60 rounds; 18-30 builders a game lost to home spikes in Merch aland B / Fable lofoten A,
        # scratchpad agC/losses.md 5). Not out in the field: local aland v75 seed 1, our raider held at (19,27) at r75
        # lost its raid spike and the game (core killed r667; won r367 when it crossed)
        fight = self.djob is not None and self.djob.get("k") == "def" and self.djob.get("kind") == "spike"
        stay = not fight and not cross and m.core is not None and m.core_cheb(here, m.core) <= HOME_POCKET
        # nav walks round units within 2 steps of the start only, so a unit that stands still sends the walk one way
        # from one tile and back from the next (2 steps off it the way past it is open again). A unit that stood
        # within 2 of last round's start is still walked round while it stands there: local senja B vs v75 seed 1
        # r782-r815, our builder for counter-sentinel tile (17,18) stepped (17,22) <-> (16,22) 34 rounds round our
        # own builder standing at (18,23), the core 500 -> 0 at r909 with 7,000+ ammo.
        occ = m.obot | set(m.ebot)
        gr, gb = getattr(self, "gblock", (-9, ()))
        held = {v for v in gb if v in occ and v != here and v not in goals} if m.round - gr <= 1 else set()
        res = nav.walk(m, here, goals, held or None, 3000, self.danger if avoid_danger else None, stay=stay)
        if res is None and held:
            held = set()
            res = nav.walk(m, here, goals, None, 3000, self.danger if avoid_danger else None, stay=stay)
        self.gblock = (m.round, held | {v for v in occ if v != here and m.man(here, v) <= 2})
        if res is None or res[0] < 0:
            return False
        # a goal a few tiles off whose only safe walk goes round the map (detour_cap, set by s_defend / s_repair): not
        # taken (self.far), the caller bans it. Local tjorn v75 seed 1 r14-r60: three builders sent to the far side of
        # an enemy spike 6 tiles from them, walks of 23-26 through the enemy half, stepped back and forth between two
        # tiles for 45 rounds with 250-330 Ti in stock and the north ore unseen; server v122 vs 13-17: tjorn 1/5.
        cap = getattr(self, "detour_cap", None)
        if cap is not None and res[1] > min(m.man(here, g) for g in goals) + cap:
            self.far = True
            return False
        # nav.walk falls back to a walk through the danger when no safe one exists; from a safe tile that first step into
        # an enemy spike's reach is not taken: s_safety steps the builder out again the next round and the walk sends it
        # back, one hit (12) every 4 rounds until it dies. Local v16 vs v75 dovre seed 1: 9 of 12 builders killed by
        # spikes stepped (5,5)<->(6,5) under spike (7,4) with SAFE.out every other round (r616-r961); server v130/v133
        # vs top 5: 318 of 425 builders lost died beside an enemy spike, 209 of them moving with a safe step open in
        # most of their rounds in its reach (scratchpad agB/bdeath2.py).
        # (a sentinel's fire line is one tile wide and is still crossed)
        if avoid_danger and res[0] >= 0 and here not in self.danger:
            dx, dy = CD[res[0]]
            if m.spike_danger(here + dy * m.W + dx):
                if not cross:
                    return False
                self.mark(ct, "GO.cross", m.xy(here + dy * m.W + dx))
        d = CARD[res[0]]
        if ct.can_move(d):
            ct.move(d)
            return True
        # blocked by a unit: try the other cardinal steps that do not increase the distance much
        for k in m.o4:
            if k != res[0] and ct.can_move(CARD[k]):
                dx, dy = CD[k]
                v = here + dy * m.W + dx
                if v not in self.danger and v not in m.emine:
                    if self.stuck >= 2:
                        ct.move(CARD[k])
                        return True
        return False

    def feeds_into(self, s):
        """s is the tile a standing conveyor of ours points into while s holds no piece of our line: the open end of a
        chain being laid from its harvester (the rest of its plan lives only in that builder's job, so the other
        builders' wallsite / standmine / trap / spike sites do not see it) or of a line whose next tile was never
        remembered (not in mem.net / mem.broken). A mine, spike or barrier there stops everything upstream of it: a
        conveyor outputs only into a building that takes resources (docs/florent-docs.md 1157). Local v16 vs v75 62
        games (E37, experiments/2026-12-04-selfblock/selfblock.py): 63 of our mines / spikes / barriers went down in
        front of a standing feeder of ours, 48 with harvesters upstream; sognefjord A barrier (11,15) r470
        (DEF.wallsite) in front of conveyor (12,15) west laid at r462, stood to r1000 (530 rounds, 1 harvester cut);
        sognefjord B barrier (22,9) r552, 448 rounds; lofoten B barrier (15,10) r757, 243 rounds, 2 harvesters.
        Marked FEED.skip (at most once a round per builder) when it refuses a site (cuts with line=True)."""
        m = self.mem
        bk, bt, bdir = m.bk, m.bt, m.bdir
        if bt[s] == T_OWN and bk[s] in (K_CONV, K_SPLIT, K_HARV):
            return False
        for v, d in m.nb4(s):
            # v lies in direction d from s; its conveyor points back into s when it faces the opposite way
            if bk[v] == K_CONV and bt[v] == T_OWN and bdir[v] == (d + 2) % 4 + 1:
                if self.feed_detour(v, s):
                    continue                  # the chain at v turns past s at the price of a one-tile bypass
                if getattr(self, "_feed_mk", None) != m.round:
                    self._feed_mk = m.round
                    ct = getattr(self, "_ct", None)
                    if ct is not None:
                        self.mark(ct, "FEED.skip", m.xy(s), "from", m.xy(v))
                return True
        return False

    def feed_detour(self, v, s, cap=600):
        """The line whose open end is conveyor v (pointing into s) can still reach the core without s, no longer than
        through s plus a one-tile bypass (2 more conveyors, 6 Ti: what going round one blocked tile costs on a grid).
        User 2026-12-04 19:4x: "다른 bfs 길이 있거나 상대 스파이크의 위치에 의한 변수" - a site in front of our line is
        refused only when it really ends that line. Walk: buildable tiles out of every known enemy spike's reach (a
        conveyor laid there dies to it, nav spike_danger); goals: our core's ring tiles and our conveyors that reach
        the core. Breadth-first from the goals, once per (round, s)."""
        alt, through = self.detour_len(v, s, cap)
        return alt is not None and (through is None or alt <= through + 2)

    def detour_len(self, v, s, cap=600):
        """(alt, through): conveyors from a tile beside v (not s) to the core ring / a connected belt without s, and the
        same with s allowed (None when no such walk). feed_detour's walk, once per (round, v, s); split out for W2
        (wall_round, defence loop 4d41428)."""
        m = self.mem
        c = getattr(self, "_fd", None)
        if c is None or c[0] != m.round:
            c = self._fd = (m.round, {}, None)
        if (v, s) in c[1]:
            return c[1][(v, s)]
        if m.core is None:
            return None, None
        # Once per round: the goals, the tiles out of enemy spike reach and the walk with nothing blocked. Server v153
        # (cf629ad, the first build with this check): our builders' TLE turns 648 in the 35 top-5 games against 90 for
        # v152, one home builder 37-85 TLE rounds with 0 actions in 5 games (Merch aland r759-905 at (6,12)); the walk
        # ran twice per candidate site with nav spike_danger looping over every remembered enemy turret per tile
        # (experiments/2026-12-04-ideas, agent report 20:3x). Now one full walk a round and, per site, a walk that
        # stops at the first tile beside v it reaches (breadth-first: that is the shortest).
        base = c[2]
        if base is None:
            foot = set(m.core_tiles(m.core))
            conn = m.connected()
            goals = set()
            for f in foot:
                for u, _ in m.nb4(f):
                    if u not in foot:
                        goals.add(u)
            goals |= conn
            sp = [j for j, (k, _) in m.eturret.items() if k == K_SPIKE]
            bad = set()
            for j in sp:
                bad.add(j)
                bad.update(m.nb8(j))
            starts = [g for g in m.order(goals) if g in conn or m.buildable(g)]
            base = (foot, set(goals), bad, starts, None)
            c = self._fd = (c[0], c[1], base)
        foot, goals, bad, starts, full = base

        def walk(block, stop=None):
            dist = {}
            todo = []
            for g in starts:
                if g != block:
                    dist[g] = 0
                    todo.append(g)
                    if stop is not None and g in stop:
                        return dist[g]
            k = 0
            while k < len(todo) and len(dist) < cap:
                u = todo[k]
                k += 1
                for w, _ in m.nb4(u):
                    if w in dist or w == block or w in foot or w in bad or not m.buildable(w):
                        continue
                    dist[w] = dist[u] + 1
                    if stop is not None and w in stop:
                        return dist[w]
                    todo.append(w)
            return None if stop is not None else dist

        if full is None:
            full = walk(None)
            self._fd = (c[0], c[1], (foot, goals, bad, starts, full))
        through = full.get(s)
        alt = walk(s, {w for w, _ in m.nb4(v) if w != s})
        c[1][(v, s)] = (alt, through)
        return alt, through

    def cuts(self, s, limit=80, line=True, blocked=None):
        """True when a blocking building on s would split the walkable tiles around it (our own spike walling our
        base in: game b226 r100, docs/build-v16-2026-12-02.md 5), or s is a tile our own line ran over and lost (it
        waits for repair: an own spike there kept the line dead; server v113 vs Clankers lofoten: north line cut at
        r87, own spike on (6,2) at r273, 500 Ti collected by r100 and none after; own spikes or barriers on a former
        own line tile in 18 of 35 v113 games, experiments/2026-12-03-v16/own_block.py).
        blocked: tiles nobody walks now (an enemy spike's reach); a split that they already make is not counted, nor
        a block on a tile of blocked."""
        m = self.mem
        if line and (s in m.broken or (s in m.net and not (m.bk[s] == K_CONV and m.bt[s] == T_OWN))):
            return True
        if line and self.feeds_into(s):
            return True
        # the 8 tiles beside our core are its inlets (one stack a round each): server v113/v114 put own turrets there
        # by r300 in 63-71% of games, top teams 0-5% (experiments/2026-12-03-v16/core_side.py); fano v114 vs
        # Clankers: own spike on (3,5) at r40 stopped our only line, 20 Ti in 1000 rounds
        if m.core is not None and m.core_cheb(s, m.core) == 1:
            ct_ = m.core_tiles(m.core)
            if any(v in ct_ for v, d in m.nb4(s)):
                return True
        if blocked is not None and s in blocked:
            # s itself is in an enemy spike's reach: no builder walks it while that spike stands (go() does not step
            # into a reach from outside it), so a block on s splits nothing that is not split already; unblock() takes
            # our spike down once the reach is gone. Local lofoten v75 seed 1 (4ff69d5): enemy spike (6,6) beside our
            # home ore (5,5)-(5,6) from r42; the side tile (7,5) with its safe stand (7,4) was refused as a cut of
            # (7,4)|(8,5) (wall (8,4)), the builders picked (7,7), whose stand (8,7) has no safe walk, stepped
            # (6,4)<->(7,4) r55-r77 with 305-343 Ti, then DEF.far; the spike lived to the core kill at r220 and the
            # home ore had no harvester from r51 on
            return False
        nbs = [v for v, d in m.nb4(s) if m.walkable(v) and (blocked is None or v not in blocked)]
        if len(nbs) <= 1:
            return False
        # a cut is a pocket: some side of s whose walkable tiles, with s blocked, are all found (the search ran dry)
        # without reaching the other sides. A search that only ran out of its budget proved nothing; it used to count
        # as a cut, so in a built-up base the last empty tiles by our line (long walks round our own barriers and
        # spikes) were refused to wallsite, act_bot and the spike answers alike. Server v155 lofoten B vs Merch
        # (1f53e278 g2): (21,20) between our new line (20,20) and our conveyor (22,20) under a parked enemy builder;
        # from (22,20) the other sides are 88 tiles away by this search (limit 80), so the site was a "cut"; the enemy
        # spiked it at r293 and cut our trunk to r401 (scratchpad sym/cutchk.py on the replay board)
        from collections import deque
        for v0 in nbs:
            seen = {v0}
            dq = deque([v0])
            want = set(nbs) - {v0}
            n = 0
            while dq and want and n < limit:
                u = dq.popleft()
                n += 1
                for v, d in m.nb4(u):
                    if v == s or v in seen or not m.walkable(v) or (blocked is not None and v in blocked):
                        continue
                    seen.add(v)
                    want.discard(v)
                    dq.append(v)
            if not want:
                return False          # every side joins the others
            if not dq:
                return True           # this side is a pocket
        return False                  # every side is larger than the search: no pocket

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
        # CPU valve (H3): _cpu_turn is set here and cleared at the end of the turn, so a set flag at the start means the
        # last turn was cut off (server v153: Erebus inari, a builder 5 tiles from our core over the limit every round
        # r108-r1000 with no action; 8 of 35 games with a 50+ round stall). A cut-off full turn starts a stretch of
        # cut-short turns (only s_safety, last walk, s_idle); the stretch doubles while full turns are still cut off and
        # ends as soon as one fits.
        if getattr(self, "_cpu_turn", None) is not None:
            if getattr(self, "_cpu_full", True):
                n = self._cut_n = min(getattr(self, "_cut_n", 0) + 1, 6)
                self._cut_until = r + min(CUT_MAX, 1 << n) - 1
            else:
                self._cut_until = max(getattr(self, "_cut_until", r), r)   # the short turn itself was cut: stay short
        self._cpu_turn = r
        self.ct = ct                      # for marks from helpers that take no ct (econ.earning)
        m = self.mem
        b = self.board
        b.read(ct)
        if self.idx is None:
            n, rr = b.spawn()
            self.idx = n if ((r - 1 - rr) & 1023) <= 1 and n > 0 else (ct.get_id() % 8) + 1
            # the claim slot: our number's slot when its heartbeat (the claim word's round) is older than 2 rounds, else
            # the first such slot. By number alone builder 9 (born r688) wrote slot 0 over live builder 1 in local
            # andoya A (health check 2026-12-04); reinforcement raiders and sentries raise the numbers further
            live = {k for k, j in b.claim_slots(r, 2)}
            self.slot = (self.idx - 1) % N_CLAIM
            if self.slot in live:
                for k in range(N_CLAIM):
                    if k not in live:
                        self.slot = k
                        break
        m.sense(ct, r)
        if not hasattr(self, "mwatch"):
            self.mwatch = {}
        comms.mine_watch(self.mwatch, ct, m, self.board)
        for uid, j, i in m.spk_new:
            self.mark(ct, "DEF.spiker", uid, "n=%d" % m.spiker[uid][0], m.xy(j), "spike", m.xy(i))
        self.note_stock(ct, r)        # defense.py: a delivery seen in the stock lifts the zero-income hold
        self.sentry_check(ct, r)
        self.reinf_check(ct, r)       # raid.py: spawned as a reinforcement raider
        self._ct = ct
        self.alarm = 0
        self.spike_need = getattr(self, "spike_need", False)
        if not hasattr(self, "eprev"):
            self.eprev = {}
        here = self.me(ct)
        self.stuck = self.stuck + 1 if here == self.last_pos else 0
        if self.last_pos is not None and m.man(here, self.last_pos) > 1 and getattr(m, "_hop", None) is None:
            self.note_throw(ct, r, self.last_pos)
        self.last_pos = here
        self.probe_mines(ct, r, here)
        self.phase, self.since, self.home, self.heal_need, self.pulse_need, self.contact = b.stance()
        self.note_heal(ct, r)         # econ.py: the enemy core's healers, when it is in sight in SIEGE
        ec = b.ecore()
        if m.ecore is None and ec is not None:
            m.ecore = ec
        if m.ecore is not None and ec is None:
            b.put_ecore(ct, m.ecore)
        elif m.ecore is None and ec is None and len(m.syms) == 1 and m.enemy_core_guess() is not None:
            # a symmetry settled by one builder (core / ore / wall evidence, symm.py) reaches the others through the
            # enemy core it implies: each builder narrows the symmetry from its own sight only, and server lofoten B
            # (1f53e278 game 2) r55-r61 two builders still walked to the mirror-x / mirror-y images while the raider
            # had settled rot by r21 (local repro, seat B vs v75: builders 2 / 4 kept [rot, mx] / [rot, my] to r72)
            b.put_ecore(ct, m.enemy_core_guess())
        # danger: the reach of known enemy spikes, and the fire line of enemy sentinels / gunners whose facing we saw
        # (a sentinel hits 18 every 2 rounds along one line, 5 straight / 4 diagonal; gunner 7 a round, 3 / 2; neither
        # turns: R-TUR-02). Local b226 A vs v75 (x): sentinel (2,7) on our core's column shot 150 times from r107 to
        # the core's death at r407; the builders sent to it walked up that column and died after 1-2 steps.
        dz = set()
        W = m.W
        for i, (k, rr) in m.eturret.items():
            if k == K_SPIKE:
                dz.add(i)
                dz.update(m.nb8(i))
            elif k in (K_SENT, K_GUN) and i in m.efacing:
                dx, dy = D8[m.efacing[i]]
                reach = (4 if dx and dy else 5) if k == K_SENT else (2 if dx and dy else 3)
                x, y = i % W, i // W
                for n in range(1, reach + 1):
                    if not m.inb(x + dx * n, y + dy * n):
                        break
                    dz.add(m.idx(x + dx * n, y + dy * n))
        # an enemy launcher picks up any builder on its 8 tiles (reload 1, docs/florent-docs.md 1100): those tiles are
        # danger too. Server v130/v133 vs the top five: 437 throws of our builders in 37 games, 79 of them dead within
        # 3 rounds; Fable aland A (lost by 140) launcher (19,27) threw 13 builders onto a mine it re-laid at (19,24),
        # 15 dead (~1,644 Ti); Merch aland A launcher (19,26) threw three builders 282 times r213-r999 (agC/losses.md 3)
        dz |= hop.enemy_launcher_reach(m)
        if self.tban:
            for t in [t for t, until in self.tban.items() if until <= r]:
                del self.tban[t]
            dz.update(self.tban)
        self.danger = dz
        self._cpu_full = r > getattr(self, "_cut_until", -1)
        if not self._cpu_full:
            self.mark(ct, "CPU.cut", "n=%d" % self._cut_n, "until=%d" % self._cut_until)
            last = getattr(self, "_cpu_last", None)
            claim = last[2] if last is not None else (here, 0)
            if not self.s_safety(ct, r):
                g = getattr(self, "gwant", None)
                if g is None or not self.go(ct, g[1]):
                    self.s_idle(ct, r)
            x, y = m.xy(claim[0])
            b.put_claim(ct, self.slot, r, x, y, claim[1], 0, False)
            self._cpu_turn = None
            return
        self.report(ct, r)
        self.want_sentry(ct, r)
        self.want_reinf(ct, r)        # raid.py: ask for a reinforcement raider (crisis + calculator)
        self.unblock(ct)
        self.prune(ct, r)            # own spikes whose job is done: destroyed (free), prune.py
        if r % 5 == 0:
            self.track_orphans(r)
        hint = self.ore_hint(ct, r)
        claim = (here, 0)
        done = False
        could_act = ct.can_act()
        steps = (self.s_safety, self.s_recall, self.s_healcore, self.s_trap, self.s_defend, self.s_standmine, self.s_wallsite, self.s_unmine,
                 self.s_repair,
                 self.s_ring, self.s_siege, self.s_raid, self.s_econ, self.s_scout, self.s_pulse, self.s_prune, self.s_holes,
                 self.s_explore)
        if self.sentry is not None:
            steps = (self.s_sentry,)     # a sentry builder: its whole turn is sentry.py
        # CPU guard (H3): server v153, a home builder's turn was cut off 37-85 rounds in a row with no action (648 TLE
        # turns in 35 games). A step whose measured cost does not fit in what is left of the round is skipped; when it
        # was last round's acting step, its last walk (gwant) and claim are carried on instead, so the round still moves
        cpu = ct.get_cpu_time_elapsed
        cst = self.__dict__.setdefault("_cpu", {})    # step name -> [costs of its last runs, rounds skipped, skip cap]
        cut = getattr(self, "_cpu_in", None)
        if cut is not None:                                 # last round's turn was cut off inside this step: it does not
            e = cst.setdefault(cut, [[], 0, CPU_SKIP_MAX])  # run again until it fits, and a forced run waits twice as
            if e[0] == [10000]:                             # long after each cut in a row
                e[2] = min(CUT_MAX, e[2] * 2)
            e[0] = [10000]
            self._cpu_in = None
        last = getattr(self, "_cpu_last", None)
        el = cpu()
        for step in steps:
            nm = step.__name__
            e = cst.get(nm)
            if e is not None and e[0]:
                need = max(e[0])
                if el + need > CPU_LIMIT_US and e[1] < e[2]:
                    e[1] += 1
                    self.mark(ct, "CPU.skip", nm, "us=%d" % el, "need=%d" % need)
                    if last is not None and last[0] == nm and last[1] == r - 1:
                        g = getattr(self, "gwant", None)
                        if g is not None and g[0] == r - 1:
                            self.go(ct, g[1])
                        claim = last[2]
                        self._cpu_last = (nm, r, claim)
                        done = True
                        break
                    continue
                e[1] = 0
            t0 = el
            self._cpu_in = nm
            res = step(ct, r)
            self._cpu_in = None
            el = cpu()
            e = cst.setdefault(nm, [[], 0, CPU_SKIP_MAX])
            e[0] = ([c for c in e[0] if c != 10000] + [el - t0])[-CPU_WIN:]
            e[2] = CPU_SKIP_MAX
            if res:
                if isinstance(res, tuple):
                    claim = res
                self._cpu_last = (nm, r, claim)
                done = True
                break
        if not done or claim[1] == 0:
            self.idle_n += 1
        else:
            self.idle_n = 0
        if not done:
            if self.s_retire(ct, r):
                self._cpu_turn = None
                self._cut_n = 0
                return
            self.s_idle(ct, r)
        # neither moved nor acted (as the replays count idle) for STILL_MAX rounds far from the core: recalled home
        if self.me(ct) == here and (ct.can_act() or not could_act):
            self.still = getattr(self, "still", 0) + 1
        else:
            self.still = 0
        # (not the raider or a siege builder: their waits are their job; local hallands topraid seed 1, the raider
        # recalled from (26,19) at r124 left the enemy free and our core fell at r239, won at r429 without)
        if self.still >= STILL_MAX and m.core is not None and m.core_cheb(here, m.core) > 16 and \
                not self.siege_member():
            self.still = 0
            self.recall = r + 40
            j = self.job
            if j is not None and j.get("k") == "ore":
                self.ban[("ore", j["o"])] = r + 80
            self.job = None
            self.djob = None
            self.mark(ct, "RECALL", "d=%d" % m.core_cheb(here, m.core))
        x, y = m.xy(claim[0])
        sw = getattr(self, "sflag", -1) == r
        if sw or claim[1] == J_SIEGE:
            hint = self.heal_word()       # a siege word carries the enemy core's healers (comms.siege_heal), not a hint
        b.put_claim(ct, self.slot, r, x, y, claim[1], hint, sw)
        self._cpu_turn = None
        self._cut_n = 0

    def note_throw(self, ct, r, src):
        """We jumped more than one step without a hop of our own: an enemy launcher beside src threw us. The tiles
        round src (and the reach of any known enemy launcher there) are avoided and dropped as goals for THROW_BAN
        rounds, and a job whose target sits there is given up for as long, so the builder does not walk back into the
        throw (Merch aland A: thrown 282 times walking back to (20,25); agC/losses.md 3)."""
        m = self.mem
        bad = set(m.nb8(src))
        bad.add(src)
        for L in list(bad):
            k = m.eturret.get(L)
            if k is not None and k[0] == K_LAU:
                bad.update(m.nb8(L))
        until = r + THROW_BAN
        for t in bad:
            self.tban[t] = until
        j = self.job
        if j is not None and j.get("k") == "ore" and min(m.cheb(j["o"], t) for t in bad) <= 1:
            self.ban[("ore", j["o"])] = until
            self.job = None
        dj = self.djob
        if dj is not None and dj.get("k") == "def" and min(m.cheb(dj["t"], t) for t in bad) <= 1:
            self.ban[("far", dj["t"])] = until
            self.djob = None
        if self.expl is not None and self.expl[0] in bad:
            self.expl = None
        self.mark(ct, "THROWN", m.xy(src))

    # ================================================================ hidden enemy mines
    def probe_mines(self, ct, r, here):
        """Enemy mines are hidden (is_tile_empty says empty) but take the tile: with the action ready and Ti for a
        barrier, a seen-empty, bot-free side tile where can_build_barrier fails holds one (probe 2026-12-03,
        scratchpad mtest on b108: the mine tile read empty/passable/unbuildable, all others buildable). We lose ~2
        builders a game to them, top teams ~0. Before any action of this turn, so the cooldown does not fake it."""
        m = self.mem
        if not ct.can_act() or ct.get_global_resources() < ct.get_barrier_cost():
            return
        for v, d in m.nb4(here):
            e = m.env[v]
            if e == E_WALL or e == E_VOID or v in m.ebot or v in m.obot:
                continue
            if m.bk[v] != K_NONE and v not in m.emine:
                continue
            p = m.pos(v)
            if ct.can_build_barrier(p):
                if v in m.emine:
                    del m.emine[v]
                    m.bk[v] = K_NONE
                    m.bt[v] = T_NONE
                continue
            if v not in m.emine and ct.is_tile_empty(p) and ct.is_tile_passable(p):
                m.emine[v] = r
                m.bk[v] = K_MINE
                m.bt[v] = T_ENEMY
                self.mark(ct, "MINE.seen", *m.xy(v))

    def s_trap(self, ct, r):
        """A mine on the tile a moving enemy builder reaches next if it keeps its step (seen one tile away last turn).
        Clankers lay 81% of their killing mines with an enemy builder within 2 and it steps on them in a median 2
        rounds; our ring mines killed 0 builders in 105 server games (experiments/2026-12-03-v16/mine_kills.py). A
        mine kills a builder (40 = its HP), costs 6 Ti and adds 1% to every cost: mines on any tile next to a nearby
        enemy builder (first try) laid 36 a game against CUTT and killed none (its builders stand and cut)."""
        m = self.mem
        prev = self.eprev
        self.eprev_last = prev            # last round's enemy builder tiles (standmine.py: walking in)
        self.eprev = {u: i for i, u in m.ebot.items()}
        if not m.ebot or not ct.can_act() or self.board.mines_off() or self.spare(ct, r) < ct.get_mine_cost():
            return False
        here = self.me(ct)
        W = m.W
        for e, u in m.ebot.items():
            q = prev.get(u)
            if q is None or q == e or m.man(q, e) != 1:
                continue
            ex, ey = e % W, e // W
            nx, ny = 2 * ex - q % W, 2 * ey - q // W
            if not m.inb(nx, ny):
                continue
            t = m.idx(nx, ny)
            if m.man(here, t) != 1 or m.bk[t] != K_NONE or t in m.ebot or t in m.obot or t in m.emine or not m.walkable(t):
                continue
            # not on a tile of our line (a gap a cut left, or one still to fill): local lofoten cutt seed 1 A, a trap mine
            # at r344 on the gap (18,13) of our line kept harvesters (23,4),(24,4) cut to r996 (agent agE chainend)
            if t in m.net or t in m.broken:
                continue
            # nor on ore (only an empty tile, as holes / raid_mine): a mine there takes the tile our harvester needs.
            # Server v147 Coreflood B samso: our trap mine on our Voltium ore (16,14) at r34 where v145 built the
            # harvester that fed 4 sentinels and the core kill at r103; v147 had no second Voltium harvester and 0
            # sentinels (experiments/2026-12-04-v147diag/results.txt 2)
            if m.env[t] != E_EMPTY:
                continue
            # nor on our core's ring (its inlets: a mine there takes the tile a conveyor needs) or a tile whose block
            # cuts our walks or lies on our line (cuts): local b081_mx_25x25 A, our trap mines on (10,7) r71, (10,8)
            # r74 and an own mine on inlet (8,6) of core (8,7) (health check 2026-12-04)
            if (m.core is not None and m.core_cheb(t, m.core) <= 1) or self.cuts(t):
                continue
            p = m.pos(t)
            if ct.can_build_mine(p):
                ct.build_mine(p)
                m.bk[t] = K_MINE
                m.bt[t] = T_OWN
                self.mark(ct, "TRAP", *m.xy(t))
                return (t, J_DEF)
        return False

    def s_unmine(self, ct, r):
        """Hit a found enemy mine beside us (5 HP, 2 per hit: 3 rounds, 6 Ti) when it sits where we build or walk:
        ore, our line or harvester tiles, the core's ring, or a tile whose mine makes a walk of ours longer (mine_slows:
        the walk from our core to one of our pieces, or this builder's own walk to its goal). Elsewhere walking around
        it is enough. The cleared tile is left empty: an own mine there would add 6 Ti and 1% to every cost (user
        2026-12-04: attack only; server Fable fano B r57-r59: Fable cleared our mine (7,4) in three hits)."""
        m = self.mem
        if not hasattr(self, "mhit"):
            self.mhit = {}                # found enemy mine beside us -> our hits on it so far
        if not m.emine or not ct.can_act():
            return False
        here = self.me(ct)
        for v in [v for v in self.mhit if v not in m.emine or m.man(here, v) != 1]:
            del self.mhit[v]
        for v, d in m.nb4(here):
            if v not in m.emine:
                continue
            useful = (m.env[v] in (E_TI, E_VOLT) or v in m.net or v in m.harv or v in m.broken
                      or (m.core is not None and m.core_cheb(v, m.core) <= 3))
            if not useful:
                # a route mine: paid only from Ti the reserve leaves, for the hits still needed
                left = -(-MINE_HP // HIT_DMG) - self.mhit.get(v, 0)
                if ct.get_global_resources() < max(left, 0) * HIT_COST + self.reserve(ct, r):
                    continue
                # once started, finish it (a builder that walked off after one hit left the mine standing: local fano
                # B vs v75 r92 (10,3)); else only when walking round costs more rounds than the hits still needed
                # (user 2026-12-04 18:4x: break it when the mine breaks our shortest walk)
                if v not in self.mhit and not self.mine_slows(v, here, r, max(left, 0)):
                    continue
            p = m.pos(v)
            if ct.can_fire(p):
                ct.fire(p)
                self.mhit[v] = self.mhit.get(v, 0) + 1
                self.mark(ct, "MINE.hit", *m.xy(v))
                return (v, J_FIX)
        return False

    def mine_slows(self, v, here, r, hits=0):
        """The found enemy mine on v makes one of our walks longer: from our core to one of our pieces (harvesters,
        line tiles), or this builder's last walk (go) to its goal. Compared with the same walk with v open; a mine
        that only ties with the walk round it is left."""
        m = self.mem
        cache = getattr(self, "_mslow", None)
        if cache is not None and cache[0] == r and v in cache[1]:
            return cache[1][v]
        if cache is None or cache[0] != r:
            cache = self._mslow = (r, {})
        gw = getattr(self, "gwant", None)
        own = gw[1] if gw is not None and r - gw[0] <= 1 else None
        pieces = set(m.harv) | {t for t in m.net if m.bk[t] == K_CONV and m.bt[t] == T_OWN}
        lim = m.W * m.H

        def lens():
            a = None
            if own:
                res = nav.walk(m, here, own, None, lim)
                a = res[1] if res is not None and res[0] >= 0 else None
            b = None
            if m.core is not None and pieces:
                f = nav.goal_field(m, m.core_tiles(m.core), None, lim)
                b = {}
                for t in pieces:
                    if t in f:
                        b[t] = f[t]
                    else:
                        ds = [f[u] + 1 for u, _d in m.nb4(t) if u in f]
                        if ds:
                            b[t] = min(ds)
            return a, b

        a0, b0 = lens()
        k, tm = m.bk[v], m.bt[v]
        m.bk[v] = K_NONE
        m.bt[v] = T_NONE
        try:
            a1, b1 = lens()
        except Exception:
            a1, b1 = None, None
        m.bk[v] = k                    # (the sandbox refuses finally blocks)
        m.bt[v] = tm
        # this builder's own walk: the detour (a0 - a1 steps, or no walk at all) must cost more rounds than the hits
        # left; the core-to-piece walks are walked again and again, so any detour there counts
        slow = a1 is not None and (a0 is None or a0 - a1 > hits)
        if not slow and b1:
            for t, d in b1.items():
                d0 = b0.get(t) if b0 else None
                if d0 is None or d < d0:
                    slow = True
                    break
        cache[1][v] = slow
        return slow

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
            # a spike beside pieces of ours it killed is told too (defense.threat_list, spike_holds)
            if self.near_assets(i, assets, 2) or (k == K_SPIKE and self.spike_holds(i)):
                x, y = m.xy(i)
                b.put_threat(ct, r, TH_SPIKE if k == K_SPIKE else TH_TURRET, x, y)
        # gaps in sight this round, two a round in turn: only the first two entries of broken went out before, so a
        # third gap was never reported however long it stood in sight
        fresh = [(i, v) for i, v in m.broken.items() if v[2] == r]
        if fresh:
            k = r % len(fresh)
            for i, (kind, d, rr) in (fresh[k:] + fresh[:k])[:2]:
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

    # ================================================================ 9 explore / idle
    def s_scout(self, ct, r):
        """Before r600 an idle builder looks at the unseen tiles of our half before it pulses: sight is the only way
        to learn the map (get_tile_env raises 'Position out of vision range' outside it, local probe 2026-12-04), and a
        new harvester pays its price back in about 30 rounds while a pulse turns ~70 Ti into 10 collected. Local inari
        B CUTT r100-140: the builders knew 16 ore tiles, ~15 Ti ore on our half unseen, 2,000-3,700 Ti in stock, all
        four builders pulsing; server v124 inari r100 25 harvesters to the top teams' 32."""
        if r >= 600 or self.mem.core is None or getattr(self, "scout_none", -1) > r:
            return False
        res = self.s_explore(ct, r, home=True)
        if not res:
            self.scout_none = r + 20          # nothing unseen on our half (or no agreed enemy core): look again later
        return res

    def s_explore(self, ct, r, home=False):
        m = self.mem
        here = self.me(ct)
        tgt = self.expl
        if tgt is not None and (m.env[tgt[0]] != E_UNK or r - tgt[1] > 25):
            tgt = None
        ec = m.enemy_core_guess() if home else None
        if home and tgt is not None and ec is not None and m.core_d2(tgt[0], ec) < m.core_d2(tgt[0], m.core):
            tgt = None
        if tgt is None:
            dist = nav.walk_dist_field(m, here, 2500, self.danger)
            ang = (self.idx or 1) * GOLDEN
            import math
            ux, uy = math.cos(ang), math.sin(ang)
            # the angle is taken in the seat frame (mem.set_frame): with an absolute angle builder k of seat A went
            # toward, say, the map's middle and builder k of seat B (core in the opposite corner) toward its own edge
            if m.fx:
                ux = -ux
            if m.fy:
                uy = -uy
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
                if home and (ec is None or m.core_d2(v, ec) < m.core_d2(v, m.core)):
                    continue
                # from the core's centre (doubled: tile centre 2v+1, core centre 2c+2); from its top-left tile the two
                # seats measured from points a tile apart and explored different tiles (local v16 mirror dovre r14)
                rx, ry = 2 * vx - 2 * cx - 1, 2 * vy - 2 * cy - 1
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

    def go_home(self, ct):
        """A step toward the tiles 2-4 from our core, where repairs (16), defence (12-30) and core heals reach. Server
        v130/v133 top-5: 14,311 builder-rounds idle (no move, no action, 40+ rounds) over 16 tiles from our core in 47
        losses against 3,314 in 23 wins, 12,365 of them 9+ from the enemy core too (Merch lofoten A three builders at
        (22,9)-(22,13) r365-r1000 with cut lines at home; Clankers lofoten B (5,9) r237-r1000; agC/losses.md 6)."""
        m = self.mem
        cx, cy = m.core
        goals = set()
        for y in range(max(0, cy - 4), min(m.H, cy + 6)):
            for x in range(max(0, cx - 4), min(m.W, cx + 6)):
                i = m.idx(x, y)
                if m.core_cheb(i, m.core) >= 2 and m.walkable(i) and i not in self.danger:
                    goals.add(i)
        return self.go(ct, goals)

    def s_recall(self, ct, r):
        """Recalled (no move and no action for STILL_MAX rounds over 16 tiles out, turn()): walk home for up to 40
        rounds, past every job, until within IDLE_HOME of the core."""
        m = self.mem
        if getattr(self, "recall", -1) <= r or m.core is None:
            return False
        if m.core_cheb(self.me(ct), m.core) <= IDLE_HOME:
            self.recall = -1
            return False
        if self.go_home(ct):
            return (self.me(ct), 0)
        self.recall = -1
        return False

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
        if m.core_cheb(here, m.core) > IDLE_HOME and self.go_home(ct):
            return
        if m.core_cheb(here, m.core) <= 1:
            goals = set()
            for i in m.vis:
                if m.walkable(i) and 2 <= m.core_cheb(i, m.core) <= 3 and i not in self.danger:
                    goals.add(i)
            self.go(ct, goals)
