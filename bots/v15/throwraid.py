"""throw.raid (v67, docs/build-v67-throwmaps-2026-11-30.md; params.py "throw"): the top teams' launcher raid on the
width-2 pit maps (andoya, sognefjord), for my side.

Why: on those maps every top team throws builders across the pit onto the enemy side and the landed builders spike the
enemy's lines (decoded top-vs-top games: the winner built 10-20 spikes on the loser's side by r200; against us 11-30;
we threw 0-2). A local copy of that raid (experiments/2026-11-30-v67-throw/thx_main.py) beat V65 in 16 of 16 games.

What (config per seat: (core_x, core_y), launcher tile L, wait tile Q (orthogonal neighbour of L), landing tiles T):
- The core spawns one raider at each scheduled round (first, first + period, ... cap raiders; CoreHook, before the core's
  own turn) when the stock pays a builder + keep. Each unit runs its own instance, so the spawn round is the shared
  signal: a builder whose first turn is one round after a scheduled round is a raider (Raider), not a Builder.
- A raider walks to Q, builds the launcher on L when there is none (the stock pays it) and waits on Q.
- My launcher on L (ThrowLauncher) throws the builder standing on Q onto the next landing tile of the list (round the
  list: the top teams' landings spread over several tiles, and a team that mines one tile kills only one raider).
- A landed raider (the pit between it and its first tile) takes the free tile touching the most enemy conveyors /
  splitters / harvesters it sees (not touching the enemy core, R-SPK placement), walks beside it and builds a spike when
  the stock pays a spike + keep; with none in sight it walks toward the enemy core (the map's mirror of mine). It never
  self-destructs: a cap of 3 spikes per raider then self-destruct, and a self-destruct after 60 idle rounds, each won
  fewer local games (thx copy 12 of 16 against 14 of 16; sognefjord seat B against V65 lost 2 of 2 against won 2 of 2;
  experiments/2026-11-30-v67-throw/README.md), though each live spike adds 10% and a builder 20% to my cost scale.
Marks: dl throw.raid spawn / launcher / throw / spike.

v103 (docs/build-v103-siege-rollout-2026-12-01.md): a seat entry may carry a 5th element, a dict of per-seat options:
  "sched": (first, period, cap)  this seat's raider rounds (else the tuple's own three),
  "siege": False | (dmax, bar, hvd)  this seat's throw.siege (else the map's throw.siege),
  "E": (x, y)  the enemy core's top-left (else the mirror of mine across the pit).
  "keep": Ti  the stock a raider spawn must leave above the builder's cost (else throw.keep).
L None (and Q any tile toward the enemy) is a walking raider: no launcher, it walks to the enemy core's ring at once
(the walkable maps). Mark: dl throw.raid walk (its first turn).

v109 (docs/build-v109-raider-tempo-2026-12-01.md; user review of 7d1d4735 g3 sognefjord, docs/RULINGS.md 2026-12-01 16:4x):
more per-seat options, each off when absent (the seat plays as before):
  "hop": (keep, land_min)  launcher hopping, TF's cadence (7d1d4735 g3: launchers r1/r3/r5/r7, thrown r2/r4/r6/r8, each
        gone two rounds after it was built; 31,11 -> 8,12 in 8 rounds): a raider on an odd tile with stock >= launcher +
        keep builds a launcher on an orthogonal (even) neighbour and waits; that launcher (HopLauncher: any launcher of
        mine on an even tile on such a seat, never an L tile) throws it, next round, to the free tile in r2 26 nearest the
        enemy core block at Chebyshev >= land_min (off enemy spike / launcher / turret-line tiles and my own mines, odd
        tiles first so the next hop needs no step), then self-destructs (no refund, but its +10% leaves the cost scale).
        An even tile takes one step toward the enemy first. A raider with no hop worth 3 tiles walks. Marks: dl throw.hop
        build / throw / land / stop.
  "avoid": True  the raider's walks keep off the 8 neighbours of every enemy spike it has seen (a spike hits r2 2 for 12,
        world_threat's spike_reach) and the firing tiles of the enemy gunners / sentinels it sees (line_reach); with no
        such path it stays, unless its own tile is in reach: then it keeps off the spikes only, then takes any path. Its
        siege stands too. One flood a turn when off the danger tiles (the turn's BFS is shared, siege-tle fix).
  "nostall": True  a siege raider short of a spike's Ti does not wait on the stand: it goes on to the barriers (3 Ti).

v122 (docs/build-v122-sognefjord-tf-2026-12-01.md; server v83-v88 sognefjord A vs TF: the raider went (32,9)<->(33,9) and
(30,11)<->(30,12) for 100+ rounds with nothing built; local tf84a puppet: (31,13)<->(31,14) r58-r70, (32,8)<->(33,8)
r104-r160+). Cause (debug print of the local game): each turn picks its siege job afresh from where it stands. (a) A
spike target is walked to whatever the stock; on its stand, nostall finds the stock short and moves on to a barrier,
whose stand is one step back, where the spike target is the best again. (b) A target whose stand the avoid search
reaches from one tile but not from the next (the failed search is remembered there for 5 rounds) alternates with the
next job. Seat option, off when absent:
  "commit": True  the job (kind, tile) I walk to is kept until it is built, its tile is taken, the stock no longer pays
        it or 25 rounds pass; a job whose stand I cannot reach (that search did not run out of the turn's budget) is not
        picked again for 15 rounds; no spike job is picked while the stock is short of a spike + keep. Broke (short of a
        barrier + keep): no walk to any build site (hold_turn): I stay, or stand on a free Ti ore tile of the enemy within
        Chebyshev 3 of its core (its harvester cannot be rebuilt under me), or step off a danger tile to the ring.
        (c) found after (a)/(b) were fixed (local tf85b s2, later raiders (8,14)<->(9,14) 100+ rounds): passable()
        knew only what is in sight, so a building seen from one tile was forgotten one step back and the path swung;
        with commit the raider remembers the tiles it saw blocked (walls, buildings but conveyors / splitters / my
        mines) until it sees them free. Mark: dl throw.raid broke.

v132 (docs/build-v132-raider-heal-2026-12-02.md; user review docs/RULINGS.md 2026-12-02 00:2x, TF's "sacrifice" builder:
it heals its spike until it dies). Server v80+ (experiments/2026-12-02-v132-raider-heal/sum_srv132.md): our enemy-side
spikes die to ONE enemy counter-spike (nearly all: at most one enemy spike reaches them), built 4-35 rounds after ours and
healed by the enemy; we healed them 0 times. A builder heals 4 HP for 1 Ti a round (orthogonal neighbour, not itself);
a spike deals 12 every 4 rounds to all within r2 2 (3 a round): one healer beats one counter-spike, not two. Seat option,
off when absent:
  "heal": (near, hp_leave, keep, side, ban[, cap])  the landed raider tends the spikes it built. A spike of mine is engaged
        when it is damaged or an enemy spike I know reaches it (r2 2). Each turn, before the siege job: the engaged spike
        I tend (kept while engaged and 8 rounds after, so no swing between it and the siege jobs), else the most damaged
        engaged one within Chebyshev `near` of me. Two or more enemy spikes reach it: I give it up for good and go on
        (the siege places the next spike elsewhere). Stand tiles: its orthogonal neighbours I see free, off every known
        enemy spike's reach (r2 2) and enemy turret lines, and not "exposed": a free tile in reach of both the stand and
        the spike (where an enemy side-spike would hit both) with a build tile (its walkable orthogonal neighbour) within
        Manhattan `side` - 1 of an enemy builder I see (side 1: it can build there now; 2: after one step). No stand:
        I do not stand by it (given up for `ban` rounds). On a stand: heal it when damaged and the stock keeps `keep`
        after the heal, else wait there. My HP <= hp_leave: no more tending (I cannot heal myself), the siege goes on.
        cap (optional): after `cap` rounds of tending one spike I give it up for good (drop why=cap) - local v132 runs:
        with no cap the raider stood by one spike for hundreds of rounds against a healed counter-spike and built 7.5
        spikes instead of 38.8 (mirror, sognefjord A); an unhealed counter-spike dies to my healed spike in 4 hits.
        Marks: dl throw.raid heal tend / act (first heal of a spike) / drop why=... / leave.

v133 (docs/build-v133-ore-denial-2026-12-02.md; user review docs/RULINGS.md 2026-12-02 00:2x: the top teams, TF first,
deny the ore of ours they reach first - spikes and barriers). Decoded rule (114 distinct TF games v80+): a TF barrier
stands ON the ore tile (296 of 297), a TF spike stands NEXT TO the ore (171 of 215). On sognefjord every side has only 4
voltium ores, all on the pit edge, and TF's sentinel ammo is their voltium (tf85b source game b5faf1f2 g2: V harvesters
(15,11) r48 / (16,10) r52 -> 480 V -> 57 sentinel shots -> our core r157). Seat option, off when absent:
  "deny": (r_end, ((kind, x, y[, (sx, sy)]), ...))  once the raider stands past the pit (any tile on a map without
        one) and is not waiting to be thrown, it builds a target within Manhattan 6 that is free in sight (kind "b"
        barrier, "s" spike; stock >= cost + "deny_keep" (default 0)) - the one whose stand is nearest - walking to its
        stand (sx, sy) when given, else to any orthogonal neighbour, before its hop / siege. "deny_gate": (r_by,) arms the list only when
        the raider, at its first turn (<= r_by), sees an enemy builder or turret on its side of the pit
        (deny_intruder; mark dl throw.deny gate open|off). The stand matters: barriers
        on all four sognefjord V ores close the two tiles between them and the pit, and a raider that built from there
        stayed shut in for the rest of the game (local SENTRY s1, first cut of this option); a target with a building on it is dropped (taken), one with no stand is dropped (skip), all left at r_end
        are dropped (late; silently by a raider whose first turn came after r_end). Then the raider goes on as before. Marks: dl throw.deny build / taken / skip / late.

v141 (docs/build-v141-raider-side-2026-12-02.md): v130 side.spike's answer, given to the raider. Server v80+ (v132 doc 1):
our enemy-side spike R dies to ONE enemy counter-spike S that the enemy keeps healing (Clankers 196 of 197; its healer
never hits R); healing R ourselves (v132) pinned the raider. Instead (user idea, docs/RULINGS.md 2026-12-02 00:2x (2)):
one spike T within Chebyshev 1 of both S and its healer B - T strikes B (a builder cannot heal itself: 4 strikes) and S
(with R: 6 a round against one healer's 4) - then go on. Seat option, off when absent:
  "side": (keep, wait, tend[, far])  each turn, before the v132 heal and the siege: a live spike R I built, an enemy spike
        S I see reaching it (r2 2), and an enemy builder B I see on an orthogonal neighbour of S (a heal tile) on this
        turn and my last one. T: a free EMPTY tile at Chebyshev 1 from B and S, off the enemy core collar, with a stand
        (orthogonal neighbour) off every known enemy spike's reach and turret lines that leaves me a way out once T stands
        (a flood from the stand with T and S blocked reaches 6 tiles: never trap myself), at most `far` steps (Manhattan,
        default 8). Order as sidespike._tile: the fewest heal tiles of S left out of my spikes' reach (R, T and any spike of
        mine I see); T diagonal to B; the shortest walk; the fewest enemy spikes beside T. Walk there and build when the
        stock keeps `keep` after the spike; no spike within `wait` rounds of the take: drop it (S given up 30 rounds).
        After the build: `tend` 0 = go on at once; tend > 0 = heal T from the stand while B (or another builder) stands
        on a heal tile of S, at most `tend` rounds. S is not taken again for 40 rounds. Marks: dl throw.raid side take /
        build / end why=built|tend|gone|wait|nostand|nopath|lost|trap."""
from fcode import EntityType, Position
import comms
import kterr
import mines
import world_econ

from run_dlog import dl

N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
N8 = tuple((a, b) for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b)
LINE = (EntityType.CONVEYOR, EntityType.SPLITTER, EntityType.HARVESTER)
BFS_CAP = 1200
BFS_TURN = 3            # v109 avoid: at most this many step_to searches per turn
HOP_BFS_CAP = 300       # v109 hop_walk's search for the reachable tile nearest the enemy


def opts(e):
    """The per-seat options of a seat entry (v103), {} when it has none."""
    return e[4] if e is not None and len(e) > 4 else {}


def sched(cfg, e=None):
    t = opts(e).get("sched") or cfg["throw"]["raid"]
    return set(range(t[0], t[0] + t[1] * t[2], t[1]))


def seat_of(cfg, core):
    """The (core, L, Q, T) entry of my seat, or None."""
    for e in cfg["throw"]["raid"][3:]:
        if tuple(e[0]) == tuple(core):
            return e
    return None


def _my_core(ct):
    """My core's top-left from what I see (a builder is born beside it), or None."""
    try:
        me = ct.get_team()
        for bid in ct.get_nearby_buildings():
            if ct.get_team(bid) == me and ct.get_entity_type(bid) == EntityType.CORE:
                q = ct.get_position(bid)
                xs, ys = [], []
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        p = Position(q.x + dx, q.y + dy)
                        if 0 <= p.x < ct.get_map_width() and 0 <= p.y < ct.get_map_height() and ct.is_in_vision(p) \
                                and ct.get_tile_building_id(p) == bid:
                            xs.append(p.x)
                            ys.append(p.y)
                return (min(xs), min(ys)) if xs else (q.x, q.y)
    except Exception:
        return None
    return None


def make_unit(ct, cfg):
    """A Raider for a builder born on a scheduled round, a ThrowLauncher for my launcher on an L tile, else None."""
    if not cfg["throw"]["raid"]:
        return None
    et = ct.get_entity_type()
    r = ct.get_current_round()
    if et == EntityType.BUILDER_BOT and any((r - 1) in sched(cfg, e) for e in cfg["throw"]["raid"][3:]):
        c = _my_core(ct)
        e = seat_of(cfg, c) if c is not None else None
        if e is not None and (r - 1) in sched(cfg, e):
            return Raider(ct, cfg, e)
    elif et == EntityType.LAUNCHER:
        p = ct.get_position()
        for e in cfg["throw"]["raid"][3:]:
            if e[1] is not None and tuple(e[1]) == (p.x, p.y):
                return ThrowLauncher(ct, cfg, e)
        if (p.x + p.y) % 2 == 0 and any(opts(e).get("hop") for e in cfg["throw"]["raid"][3:]):
            try:
                hv = comms.unpack_head(ct.read_store(comms.S_HEAD))
                e = seat_of(cfg, (hv[0], hv[1])) if hv[2] else None
            except Exception:
                e = None
            if e is not None and opts(e).get("hop"):
                return HopLauncher(ct, cfg, e)
    return None


def enemy_core(ct, core, e):
    """The enemy core's top-left for my seat entry: its "E" option, else the mirror of mine across the pit."""
    o = opts(e)
    if "E" in o:
        return tuple(o["E"])
    W, H = ct.get_map_width(), ct.get_map_height()
    pit = ct.get_pit()
    ex = W - 2 - core[0] if pit and pit[0] == "x" else core[0]
    ey = H - 2 - core[1] if pit and pit[0] == "y" else core[1]
    return (ex, ey)


def pos_key(ct):
    p = ct.get_position()
    return (p.x, p.y)


def cheb_block(x, y, E):
    return max(max(E[0] - x, 0, x - (E[0] + 1)), max(E[1] - y, 0, y - (E[1] + 1)))


def wide_pit(ct):
    try:
        return ct.get_pit() is not None and not ct.pit_crossable()
    except Exception:
        return False


def in_pit(p, x, y):
    """(x, y) on the pit p (ct.get_pit(), read once per unit)."""
    if not p:
        return False
    v = x if p[0] == "x" else y
    return p[1] <= v < p[1] + p[2]


class HopLauncher:
    """v109 throw hop: a launcher of mine on an even tile on a hop seat. Its first run (the round after the build): the
    builder of mine on an orthogonal neighbour (the farthest from the enemy when two) is thrown to the free tile in r2 26 nearest the enemy core block at Chebyshev >=
    land_min, at least 2 nearer than the builder stands, off danger tiles (lau._danger: Chebyshev 1 of an enemy spike or
    launcher, enemy turret lines), off my own mines and across no pit too wide; odd tiles first (cost +1). Then it
    self-destructs; with no builder to throw for 2 rounds it self-destructs too. Exceptions end the turn only."""

    def __init__(self, ct, cfg, e):
        self.cfg = cfg
        self.E = enemy_core(ct, tuple(e[0]), e)
        self.land_min = opts(e)["hop"][1]
        self.r0 = None

    def turn(self, ct):
        try:
            r = ct.get_current_round()
            if self.r0 is None:
                self.r0 = r
            if ct.can_act() and self.throw(ct):
                ct.self_destruct()
                return
            if r - self.r0 >= 2:
                dl(self.cfg, ct, "throw.hop", "stop", "launcher")
                ct.self_destruct()
        except Exception:
            return

    def throw(self, ct):
        import lau
        me = ct.get_team()
        p = ct.get_position()
        E = self.E
        srcs = []
        for a, b in N4:     # the raider stands on an orthogonal neighbour (it built me there); a diagonal one is a
            q = Position(p.x + a, p.y + b)  # home builder passing by (local tf_sognefjord_A s1: two thrown that way)
            try:
                u = ct.get_tile_builder_bot_id(q)
            except Exception:
                continue
            if u is not None and ct.get_team(u) == me:
                srcs.append((-cheb_block(q.x, q.y, E), q))
        if not srcs:
            return False
        src = sorted(srcs, key=lambda s: (s[0], s[1].x, s[1].y))[0][1]
        d0 = cheb_block(src.x, src.y, E)
        cands = []
        for q in ct.get_nearby_tiles(26):
            d = cheb_block(q.x, q.y, E)
            if self.land_min <= d <= d0 - 2:
                cands.append((d + ((q.x + q.y) % 2 == 0), abs(q.x - src.x) + abs(q.y - src.y), q.x, q.y, q))
        if not cands:
            return False
        cands.sort(key=lambda c: c[:4])
        bad = lau._danger(ct, me)
        wide = wide_pit(ct)
        best = None
        for c in cands:         # nearest first: the first legal one
            q = c[4]
            if (q.x, q.y) in bad:
                continue
            try:
                bid = ct.get_tile_building_id(q)
                if bid is not None and ct.get_team(bid) == me and ct.get_entity_type(bid) == EntityType.MINE:
                    continue
                if wide and ct.pit_separates(src, q):
                    continue
                if ct.can_launch(src, q):
                    best = (c[:4], q)
                    break
            except Exception:
                continue
        if best is None:
            return False
        q = best[1]
        ct.launch(src, q)
        dl(self.cfg, ct, "throw.hop", "throw", "to=%d,%d d=%d>%d" % (q.x, q.y, d0, cheb_block(q.x, q.y, E)))
        return True


class CoreHook:
    """The core: one raider spawn on each scheduled round, then the core's own turn."""

    def __init__(self, inner, ct, cfg):
        self.inner = inner
        self.cfg = cfg
        p = ct.get_position()
        self.e = seat_of(cfg, (p.x, p.y))
        self.sched = sched(cfg, self.e)
        self.race_mark = False      # v82: set by botcore on a race core; a mark per raider spawned beside the race order

    def __getattr__(self, k):
        return getattr(self.inner, k)

    def turn(self, ct):
        r = ct.get_current_round()
        if self.e is not None and r in self.sched:
            try:
                self.spawn(ct, r)
            except Exception:
                pass
        self.inner.turn(ct)

    def spawn(self, ct, r):
        if ct.get_global_resources() < ct.get_builder_bot_cost() + opts(self.e).get("keep", self.cfg["throw"]["keep"]):
            return
        if world_econ.hold(self, ct, "throw_spawn", ct.get_builder_bot_cost()):
            return
        c = ct.get_position()
        Q = self.e[2]
        best = None
        for dx in (-1, 0, 1, 2):
            for dy in (-1, 0, 1, 2):
                q = Position(c.x + dx, c.y + dy)
                if ct.can_spawn(q):
                    d = (q.x - Q[0]) ** 2 + (q.y - Q[1]) ** 2
                    if best is None or d < best[0]:
                        best = (d, q)
        if best is not None:
            ct.spawn_builder(best[1])
            dl(self.cfg, ct, "throw.raid", "spawn", "at=%d,%d" % (best[1].x, best[1].y))
            if self.race_mark and self.cfg["debug"]["mark"]:
                print("raid-race core r%d spawn %d,%d" % (r, best[1].x, best[1].y))


class ThrowLauncher:
    """My launcher on L: throws the builder of mine standing on Q onto the next landing tile."""

    def __init__(self, ct, cfg, e):
        self.cfg = cfg
        self.Q = tuple(e[2])
        self.T = [tuple(t) for t in e[3]]
        self.k = 0
        self.stats = {}

    def turn(self, ct):
        qp = Position(self.Q[0], self.Q[1])
        if not ct.can_act() or not ct.is_in_vision(qp):
            return
        uid = ct.get_tile_builder_bot_id(qp)
        if uid is None or ct.get_team(uid) != ct.get_team():
            return
        n = len(self.T)
        for i in range(n):
            j = (self.k + i) % n
            t = Position(self.T[j][0], self.T[j][1])
            if ct.can_launch(qp, t):
                ct.launch(qp, t)
                self.k = j + 1
                self.stats["throws"] = self.stats.get("throws", 0) + 1
                dl(self.cfg, ct, "throw.raid", "throw", "to=%d,%d" % (t.x, t.y))
                return


class Raider:
    """A raider: to Q, the launcher on L, then (landed) spikes beside the enemy's lines."""

    def __init__(self, ct, cfg, e):
        self.cfg = cfg
        self.home = ct.get_position()
        self.core = tuple(e[0])
        self.walk = e[1] is None    # v103: a walking raider (no launcher, no throw)
        self.L = tuple(e[1]) if e[1] is not None else None
        self.Q = tuple(e[2])
        o = opts(e)
        self.E = enemy_core(ct, self.core, e)   # the enemy core: "E", else the mirror of mine across the pit
        self.siege = o["siege"] if "siege" in o else cfg["throw"]["siege"]
        self.stats = {}
        self.n_mines = 0
        # v109 options (module docstring)
        self.hop = o.get("hop")
        self.hop_on = bool(self.hop)
        try:
            self.pit = ct.get_pit()
        except Exception:
            self.pit = None
        self.hop_wait = None        # (round built, my tile) while my hop launcher stands
        self.hop_fail = {}          # tile -> round a hop launcher of mine did not throw me from it (6 rounds off)
        self.avoid = bool(o.get("avoid"))
        self.nostall = bool(o.get("nostall"))
        # v122 "commit" (module docstring): the siege job I walk to, the targets I gave up on, the broke spell's start
        self.commit = bool(o.get("commit"))
        self.job = None             # (kind, tile, round chosen)
        self.ban = {}               # tile -> round until which it is not picked again
        self.broke_r = None
        self.blk = set()            # v122 commit: tiles I saw a wall / blocking building on (until seen free)
        # nav.known_terrain (v139, kterr.py): the map's static board; an unseen wall / void tile is not passable
        self.kb = None
        if cfg["nav"].get("known_terrain"):
            got = kterr.board(ct)
            if got is not None:
                self.kb = got[1]
                dl(cfg, ct, "nav.known_terrain", "load", "map=%s raider" % got[0])
        self.esp = set()            # enemy spikes seen (until seen gone)
        self.etur = {}              # enemy gunner / sentinel tile -> its firing tiles
        self.dsp = set()            # the 8 neighbours of those spikes
        self.dln = set()            # those turrets' firing tiles
        self.dmode = 0              # 0 off, 1 spikes + lines, 2 spikes only, 3 none (step_to's fallbacks)
        # v132 "heal" (module docstring): the spikes I built, the one I tend, the ones I gave up on
        self.heal = o.get("heal")
        self.own = set()            # tiles of the spikes I built
        self.htgt = None            # [spike tile, last round it was engaged, heals]
        self.hban = {}              # spike tile -> round until which I do not tend it
        self.hoff = False           # my HP fell to hp_leave: no more tending
        self.htime = {}             # spike tile -> rounds I have tended it (the cap)
        dn = o.get("deny")          # v133 (module docstring)
        self.deny = (dn[0], [tuple(t) for t in dn[1]]) if dn else None
        self.deny_keep = o.get("deny_keep", 0)
        self.deny_from = o.get("deny_from", 0)  # v133: the deny list waits until this round (the early siege first)
        self.deny_near = o.get("deny_near", 6)  # v133: Manhattan reach of a deny target from where I stand
        self.deny_gate = o.get("deny_gate")     # None, or (r_by,): only after an early enemy on my side (docstring)
        self.side = o.get("side")   # v141 (module docstring): the spike beside a counter-spike S and its healer B
        self.stgt = None            # {"S", "B", "T", "stands", "r0", "built", "R"} while I answer one
        self.sban = {}              # S -> round until which I do not take it again
        self.sprev = (None, set())  # (round, enemy builder tiles I saw then)

    def reset_soft(self):
        pass

    def cheb_core(self, x, y):
        E = self.E
        return max(max(E[0] - x, 0, x - (E[0] + 1)), max(E[1] - y, 0, y - (E[1] + 1)))

    def passable(self, ct, x, y, me):
        W, H = ct.get_map_width(), ct.get_map_height()
        if not (0 <= x < W and 0 <= y < H) or self.cheb_core(x, y) == 0:
            return False
        if self.dmode and (x, y) != me and ((x, y) in self.dsp or (self.dmode == 1 and (x, y) in self.dln)):
            return False
        p = Position(x, y)
        if ct.is_in_vision(p):
            if ct.get_tile_builder_bot_id(p) is not None and (x, y) != me:
                return False
            env = ct.get_tile_env(p)
            if env.name in ("WALL", "VOID"):
                ok = False
            else:
                bid = ct.get_tile_building_id(p)
                ok = bid is None or ct.get_entity_type(bid) in (EntityType.CONVEYOR, EntityType.SPLITTER) or \
                    (ct.get_entity_type(bid) == EntityType.MINE and ct.get_team(bid) == ct.get_team())
            if self.commit:     # v122 commit: remember what blocks a tile once it leaves my sight (no walk-and-forget swing)
                if ok:
                    self.blk.discard((x, y))
                else:
                    self.blk.add((x, y))
            return ok
        if self.kb is not None and kterr.wall_xy(self.kb, W, x, y):
            return False
        return not self.commit or (x, y) not in self.blk

    def sense(self, ct):
        """v109 avoid: refresh the enemy spikes / gunners / sentinels I have seen and their reach (world_threat's
        spike_reach and line_reach, kept on this raider: it has no MapMem)."""
        me = ct.get_team()
        seen_sp, seen_tur = set(), {}
        for bid in ct.get_nearby_buildings():
            try:
                if ct.get_team(bid) == me:
                    continue
                k = ct.get_entity_type(bid)
                if k == EntityType.SPIKE:
                    q = ct.get_position(bid)
                    seen_sp.add((q.x, q.y))
                elif k in (EntityType.GUNNER, EntityType.SENTINEL):
                    q = ct.get_position(bid)
                    if (q.x, q.y) in self.etur:
                        seen_tur[(q.x, q.y)] = self.etur[(q.x, q.y)]
                    else:
                        seen_tur[(q.x, q.y)] = {(t.x, t.y) for t in ct.get_attackable_tiles_from(q, ct.get_direction(bid), k)}
            except Exception:
                continue
        for t in list(self.esp):
            if t not in seen_sp and ct.is_in_vision(Position(t[0], t[1])):
                self.esp.discard(t)
                self.stats["dirty"] = 1
        for t in list(self.etur):
            if t not in seen_tur and ct.is_in_vision(Position(t[0], t[1])):
                del self.etur[t]
                self.stats["dirty"] = 1
        n0 = (len(self.esp), len(self.etur))
        self.esp |= seen_sp
        self.etur.update(seen_tur)
        if (len(self.esp), len(self.etur)) == n0 and not self.stats.get("dirty"):
            return              # nothing new: the reach sets stand
        self.stats["dirty"] = 0
        self.dsp = {(a + dx, b + dy) for a, b in self.esp for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
        self.dln = set()
        for v in self.etur.values():
            self.dln |= v

    def step_to(self, ct, goals):
        if not self.avoid:
            return self._step_to(ct, goals)
        r = ct.get_current_round()
        if self.stats.get("bfs_r") != r:
            self.stats["bfs_r"] = r
            self.stats["bfs_n"] = 0
        if self.stats["bfs_n"] >= BFS_TURN:
            return "nopath"         # v109: the turn's search budget is spent (avoid makes many goals unreachable)
        key = (pos_key(ct), frozenset(goals))
        nop = self.stats.setdefault("nopath", {})
        if r - nop.get(key, -99) < 5:
            return "nopath"         # v109: the same search from the same tile found no path within 5 rounds
        pos = ct.get_position()
        me = (pos.x, pos.y)
        hot = me in self.dsp or me in self.dln
        for m in (1, 2, 3):
            if m > 1 and not hot:
                break           # off the danger tiles: no path that keeps off them = stay (one flood a turn, as before)
            if m == 2 and not self.dln:
                continue        # the same search as mode 1
            self.dmode = m if m < 3 else 0
            self.stats["bfs_n"] += 1
            res = self._step_to(ct, goals)
            self.dmode = 0
            if res != "nopath":
                if m > 1:
                    self.stats["avoid_relax"] = self.stats.get("avoid_relax", 0) + 1
                return res
        if len(nop) > 64:
            nop.clear()
        nop[key] = r
        return "nopath"

    def _step_to(self, ct, goals):
        """siege-tle fix (docs/build-siege-tle-2026-12-01.md): the BFS of one turn is shared by every step_to of that turn
        (same start, same board: a turn ends at its first move / build) and resumed, not restarted. The answer is the
        one a fresh BFS gives (same expansion order, the first goal dequeued within BFS_CAP); the cost is one flood a
        turn at most. Before, siege_turn's barrier loop flooded the map once per unreachable target (~940 nodes, ~2 ms
        each): hallands B, the walled-in siege raider, 4 floods a turn r623 -> 377 TLE turns (clk78 puppet)."""
        pos = ct.get_position()
        start = (pos.x, pos.y)
        if start in goals:
            return "there"
        if ct.get_move_cooldown() > 0:
            return "wait"
        r = ct.get_current_round()
        B = self.__dict__.get("_bfs")
        if B is None or B[0] != r or B[1] != start or B[5] != self.dmode:     # v109: one flood per avoid mode
            B = self._bfs = [r, start, [start], {start: None}, 0, self.dmode]
        q, prev = B[2], B[3]
        found = None
        for j in range(B[4]):           # goals this turn's BFS has already dequeued: the first one in order
            if q[j] in goals:
                found = q[j]
                break
        i = B[4]
        while found is None and i < len(q) and i < BFS_CAP:
            c = q[i]
            i += 1
            for a, b in N4:
                n = (c[0] + a, c[1] + b)
                if n in prev or not self.passable(ct, n[0], n[1], start):
                    continue
                prev[n] = c
                q.append(n)
            if c in goals:
                found = c
        B[4] = i
        if found is None:
            return "nopath"
        self._bfs = None
        n = found
        while prev[n] != start:
            n = prev[n]
        d = pos.cardinal_direction_to(Position(n[0], n[1]))
        if ct.can_move(d) and mines.step_guard(ct, d):
            ct.move(d)
            return "moved"
        return "blocked"

    def turn(self, ct):
        r = ct.get_current_round()
        pos = ct.get_position()
        keep = self.cfg["throw"]["keep"]
        if self.avoid:
            self.sense(ct)
        if self.deny is not None:
            if self.hop_wait is not None and (pos.x, pos.y) != self.hop_wait[1]:
                self.hop_wait = None            # landed (hop_turn's own landing bookkeeping)
                self.stats["hops"] = self.stats.get("hops", 0) + 1
                dl(self.cfg, ct, "throw.hop", "land", "at=%d,%d d=%d" % (pos.x, pos.y, cheb_block(pos.x, pos.y, self.E)))
            if self.hop_wait is None and self.deny_turn(ct, r, pos):
                return
        if self.hop_on and self.hop_turn(ct, r, pos):
            return
        if self.walk:
            if not self.stats.get("walk"):
                self.stats["walk"] = 1
                dl(self.cfg, ct, "throw.raid", "walk", "to=%d,%d" % self.E)
        elif not ct.pit_separates(pos, self.home):
            lp = Position(self.L[0], self.L[1])
            if ct.is_in_vision(lp) and ct.get_tile_building_id(lp) is None:
                if self.step_to(ct, {self.Q}) == "there" and ct.can_act() and \
                        ct.get_global_resources() >= ct.get_launcher_cost() + keep and ct.can_build_launcher(lp) and \
                        not world_econ.hold(self, ct, "throw_lau", ct.get_launcher_cost()):
                    ct.build_launcher(lp)
                    dl(self.cfg, ct, "throw.raid", "launcher", "at=%d,%d" % (lp.x, lp.y))
                return
            self.step_to(ct, {self.Q})
            return
        if self.side and self.side_turn(ct, pos, r):
            return
        if self.heal and self.heal_turn(ct, pos, r):
            return
        if self.siege:
            return self.siege_turn(ct, pos, keep)
        me = ct.get_team()
        lines = set()
        for bid in ct.get_nearby_buildings():
            if ct.get_team(bid) != me and ct.get_entity_type(bid) in LINE:
                q = ct.get_position(bid)
                lines.add((q.x, q.y))
        best = None
        for a in lines:
            for dx, dy in N8:
                s = (a[0] + dx, a[1] + dy)
                sp = Position(s[0], s[1])
                if self.cheb_core(*s) <= 1 or not (0 <= s[0] < ct.get_map_width() and 0 <= s[1] < ct.get_map_height()):
                    continue
                if not ct.is_in_vision(sp) or ct.get_tile_env(sp).name != "EMPTY" or ct.get_tile_building_id(sp) is not None:
                    continue
                if ct.get_tile_builder_bot_id(sp) is not None and s != (pos.x, pos.y):
                    continue
                sc = sum(1 for ex, ey in N8 if (s[0] + ex, s[1] + ey) in lines)
                key = (-sc, abs(s[0] - pos.x) + abs(s[1] - pos.y), s)
                if best is None or key < best[0]:
                    best = (key, s)
        if best is not None:
            s = best[1]
            sp = Position(s[0], s[1])
            stands = {(s[0] + a, s[1] + b) for a, b in N4 if self.passable(ct, s[0] + a, s[1] + b, (pos.x, pos.y))}
            if (pos.x, pos.y) in stands:
                if ct.can_act() and ct.get_global_resources() >= ct.get_spike_cost() + keep and ct.can_build_spike(sp) \
                        and not world_econ.hold(self, ct, "throw_spike", ct.get_spike_cost()):
                    ct.build_spike(sp)
                    self.stats["spikes"] = self.stats.get("spikes", 0) + 1
                    if self.heal or self.side:
                        self.own.add(s)
                    dl(self.cfg, ct, "throw.raid", "spike", "at=%d,%d" % (s[0], s[1]))
                return
            self.step_to(ct, stands)
            return
        E = self.E
        W, H = ct.get_map_width(), ct.get_map_height()
        goals = {(E[0] + a, E[1] + b) for a in range(-3, 5) for b in range(-3, 5)
                 if self.cheb_core(E[0] + a, E[1] + b) == 3 and 0 <= E[0] + a < W and 0 <= E[1] + b < H}
        self.step_to(ct, goals)

    # ---- v141 side: my spike beside an enemy counter-spike and its healer (module docstring)
    def side_turn(self, ct, pos, r):
        """True when the turn is used (a step to T's stand, the wait there for the Ti, the build, a tend heal)."""
        t = self.stgt
        if not self.own and t is None:
            return False
        keep, wait, tend = self.side[:3]
        far = self.side[3] if len(self.side) > 3 else 8
        me = ct.get_team()
        me_xy = (pos.x, pos.y)
        if not self.avoid:
            self.sense(ct)          # the enemy spikes / turret lines I know (avoid seats did this at the turn's start)
        ebs = set()
        for uid in ct.get_nearby_units():
            try:
                if ct.get_team(uid) != me and ct.get_entity_type(uid) == EntityType.BUILDER_BOT:
                    q = ct.get_position(uid)
                    ebs.add((q.x, q.y))
            except Exception:
                continue
        prev = self.sprev[1] if self.sprev[0] == r - 1 else set()
        self.sprev = (r, ebs)

        def end(why, ban):
            dl(self.cfg, ct, "throw.raid", "side", "end why=%s S=%d,%d B=%d,%d T=%d,%d" % (
                (why,) + t["S"] + t["B"] + t["T"]))
            self.sban[t["S"]] = r + ban
            self.stgt = None

        def mine_spike(q):
            qp = Position(q[0], q[1])
            if not ct.is_in_vision(qp):
                return None
            bid = ct.get_tile_building_id(qp)
            if bid is None or ct.get_team(bid) != me or ct.get_entity_type(bid) != EntityType.SPIKE:
                return False
            return bid
        if t is not None:
            S = t["S"]
            if S not in self.esp:
                end("gone", 0)
                return False
            if t["built"] is None:
                if r - t["r0"] > wait:
                    end("wait", 30)
                    return False
                if not self._free(ct, t["T"], me_xy):
                    end("taken", 30)
                    return False
            else:
                bid = mine_spike(t["T"])
                if bid is False:
                    end("lost", 40)
                    return False
                if r - t["built"] > tend or not any((S[0] + a, S[1] + b) in ebs for a, b in N4):
                    end("tend" if r - t["built"] > tend else "built", 40)
                    return False
                if me_xy in t["stands"]:        # tend: heal T while a builder of theirs mends S (T kills it, then S)
                    Tp = Position(t["T"][0], t["T"][1])
                    if bid and ct.get_hp(bid) < ct.get_max_hp(bid) and ct.can_act() and \
                            ct.get_global_resources() >= 1 + keep and ct.can_heal(Tp):
                        ct.heal(Tp)
                        self.stats["side_heals"] = self.stats.get("side_heals", 0) + 1
                    return True
                if self.step_to(ct, t["stands"]) == "nopath":
                    end("nopath", 40)
                    return False
                return True
        if t is None:
            mysp = set()
            for bid in ct.get_nearby_buildings():
                try:
                    if ct.get_team(bid) == me and ct.get_entity_type(bid) == EntityType.SPIKE:
                        q = ct.get_position(bid)
                        mysp.add((q.x, q.y))
                except Exception:
                    continue
            cands = []
            for R in list(self.own):
                ok = mine_spike(R)
                if ok is False:
                    self.own.discard(R)
                    continue
                if ok is None:
                    continue
                for S in self.esp:
                    if (S[0] - R[0]) ** 2 + (S[1] - R[1]) ** 2 > 2 or self.sban.get(S, -1) >= r or \
                            not ct.is_in_vision(Position(S[0], S[1])):
                        continue
                    for a, b in N4:
                        B = (S[0] + a, S[1] + b)
                        if B in ebs and B in prev:
                            cands.append((max(abs(S[0] - me_xy[0]), abs(S[1] - me_xy[1])), S, B, R))
            if not cands:
                return False
            for _, S, B, R in sorted(cands):
                pick = self.side_tile(ct, S, B, mysp, me_xy, far)
                if pick is None:
                    self.sban[S] = r + 10
                    dl(self.cfg, ct, "throw.raid", "side", "end why=nostand S=%d,%d B=%d,%d R=%d,%d" % (S + B + R))
                    continue
                T, stands, unc = pick
                t = self.stgt = {"S": S, "B": B, "T": T, "stands": stands, "r0": r, "built": None, "R": R}
                dl(self.cfg, ct, "throw.raid", "side", "take S=%d,%d B=%d,%d R=%d,%d T=%d,%d unc=%d" % (
                    S + B + R + T + (unc,)))
                break
            if t is None:
                return False
        T = t["T"]
        stands = {s for s in t["stands"] if s not in self.dsp and s not in self.dln}
        if not stands:
            end("nostand", 30)
            return False
        if me_xy in stands:
            Tp = Position(T[0], T[1])
            cost = ct.get_spike_cost()
            if ct.can_act() and ct.get_global_resources() >= cost + keep and ct.can_build_spike(Tp) and \
                    not world_econ.hold(self, ct, "throw_spike", cost):
                ct.build_spike(Tp)
                self.own.add(T)
                t["built"] = r
                t["stands"] = stands
                self.stats["side_spikes"] = self.stats.get("side_spikes", 0) + 1
                dl(self.cfg, ct, "throw.raid", "side", "build T=%d,%d S=%d,%d B=%d,%d R=%d,%d ti=%d" % (
                    T + t["S"] + t["B"] + t["R"] + (ct.get_global_resources(),)))
                if tend <= 0:
                    end("built", 40)
            return True
        if self.step_to(ct, stands) == "nopath":
            end("nopath", 30)
            return False
        return True

    def side_tile(self, ct, S, B, mysp, me_xy, far):
        """(T, stands, heal tiles of S left out of reach) for my spike at Chebyshev 1 from both B and S, or None (module
        docstring: v130 sidespike._tile's order)."""
        W, H = ct.get_map_width(), ct.get_map_height()
        heal = []
        for a, b in N4:             # S's heal tiles: its orthogonal neighbours a builder can stand on (R-HEAL-01)
            h = (S[0] + a, S[1] + b)
            if not (0 <= h[0] < W and 0 <= h[1] < H):
                continue
            hp = Position(h[0], h[1])
            if ct.is_in_vision(hp):
                if ct.get_tile_env(hp).name in ("WALL", "VOID"):
                    continue
                hb = ct.get_tile_building_id(hp)
                if hb is not None and ct.get_entity_type(hb) not in (EntityType.CONVEYOR, EntityType.SPLITTER):
                    continue
            heal.append(h)
        best = None
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                T = (B[0] + dx, B[1] + dy)
                if not (dx or dy) or T == S or max(abs(T[0] - S[0]), abs(T[1] - S[1])) > 1:
                    continue
                if not (0 <= T[0] < W and 0 <= T[1] < H) or self.cheb_core(*T) <= 1:
                    continue
                Tp = Position(T[0], T[1])
                if not self._free(ct, T, None) or ct.get_tile_env(Tp).name != "EMPTY":
                    continue
                stands = set()
                for a, b in N4:
                    st = (T[0] + a, T[1] + b)
                    if st in (S, B) or st in self.dsp or st in self.dln or not (0 <= st[0] < W and 0 <= st[1] < H):
                        continue
                    if abs(st[0] - me_xy[0]) + abs(st[1] - me_xy[1]) > far:
                        continue
                    if not ct.is_in_vision(Position(st[0], st[1])) or not self.passable(ct, st[0], st[1], me_xy):
                        continue
                    if self.side_trapped(ct, st, {T, S}, me_xy):
                        continue
                    stands.add(st)
                if not stands:
                    continue
                cov = set(mysp) | {T}
                unc = sum(1 for h in heal if h != T and not any(max(abs(h[0] - m[0]), abs(h[1] - m[1])) <= 1
                                                                for m in cov))
                d = min(abs(st[0] - me_xy[0]) + abs(st[1] - me_xy[1]) for st in stands)
                ne = sum(1 for e in self.esp if max(abs(e[0] - T[0]), abs(e[1] - T[1])) <= 1)
                key = (unc, 0 if dx and dy else 1, d, ne, T)
                if best is None or key < best[0]:
                    best = (key, T, stands, unc)
        return None if best is None else best[1:]

    def side_trapped(self, ct, st, block, me_xy, need=6):
        """A flood from st (block = T and S taken) reaching fewer than `need` tiles: standing there to build T would shut
        me in (v133's lesson: the raider walled itself in with its own barriers, local SENTRY s1)."""
        seen = {st}
        q = [st]
        i = 0
        while i < len(q) and len(seen) < need:
            c = q[i]
            i += 1
            for a, b in N4:
                n = (c[0] + a, c[1] + b)
                if n in seen or n in block or not self.passable(ct, n[0], n[1], me_xy):
                    continue
                seen.add(n)
                q.append(n)
        return len(seen) < need

    # ---- v132 heal: tend the spikes I built (module docstring)
    def heal_turn(self, ct, pos, r):
        """True when the turn is used (a heal, the wait on a stand, a step to a stand)."""
        if self.hoff or not (self.own or self.htgt):
            return False
        near, hp_leave, hkeep, side, ban = self.heal[:5]
        cap = self.heal[5] if len(self.heal) > 5 else None
        me = ct.get_team()
        me_xy = (pos.x, pos.y)
        if not self.avoid:
            self.sense(ct)          # the enemy spikes / turret lines I know (avoid seats did this at the turn's start)
        live = {}
        for t in list(self.own):
            tp = Position(t[0], t[1])
            if not ct.is_in_vision(tp):
                continue
            bid = ct.get_tile_building_id(tp)
            if bid is None or ct.get_team(bid) != me or ct.get_entity_type(bid) != EntityType.SPIKE:
                self.own.discard(t)
                continue
            live[t] = bid
        cur = self.htgt
        if cur is not None and cur[0] not in live:
            dl(self.cfg, ct, "throw.raid", "heal", "drop at=%d,%d why=%s heals=%d" % (
                cur[0][0], cur[0][1], "lost" if cur[0] not in self.own else "unseen", cur[2]))
            self.htgt = cur = None
        if ct.get_hp() <= hp_leave:
            self.hoff = True
            dl(self.cfg, ct, "throw.raid", "heal", "leave hp=%d heals=%d" % (ct.get_hp(), self.stats.get("heals", 0)))
            self.htgt = None
            return False

        def hits(t):
            return [e for e in self.esp if (e[0] - t[0]) ** 2 + (e[1] - t[1]) ** 2 <= 2]

        def engaged(t):
            b = live[t]
            return bool(hits(t)) or ct.get_hp(b) < ct.get_max_hp(b)
        if cur is not None:
            if engaged(cur[0]):
                cur[1] = r
            elif r - cur[1] > 8:
                self.htgt = cur = None
        if cur is None:
            best = None
            for t, b in live.items():
                if self.hban.get(t, -1) >= r or max(abs(t[0] - me_xy[0]), abs(t[1] - me_xy[1])) > near or not engaged(t):
                    continue
                k = (ct.get_hp(b), abs(t[0] - me_xy[0]) + abs(t[1] - me_xy[1]), t)
                if best is None or k < best:
                    best = k
            if best is None:
                return False
            cur = self.htgt = [best[2], r, 0]
            dl(self.cfg, ct, "throw.raid", "heal", "tend at=%d,%d hp=%d n=%d" % (
                best[2][0], best[2][1], best[0], len(hits(best[2]))))
        S = cur[0]
        n = len(hits(S))
        if cap is not None:     # the duel cap: a counter-spike the enemy keeps healing pins me; go on to the next target
            self.htime[S] = self.htime.get(S, 0) + 1
            if self.htime[S] > cap:
                self.hban[S] = 10 ** 6
                dl(self.cfg, ct, "throw.raid", "heal", "drop at=%d,%d why=cap n=%d heals=%d" % (S[0], S[1], n, cur[2]))
                self.htgt = None
                return False
        if n >= 2:          # rule 2: two counter-spikes out-damage one healer (6 > 4 a round)
            self.hban[S] = 10 ** 6
            dl(self.cfg, ct, "throw.raid", "heal", "drop at=%d,%d why=spikes%d heals=%d" % (S[0], S[1], n, cur[2]))
            self.htgt = None
            return False
        ebs = []
        for uid in ct.get_nearby_units():
            try:
                if ct.get_team(uid) != me and ct.get_entity_type(uid) == EntityType.BUILDER_BOT:
                    q = ct.get_position(uid)
                    ebs.append((q.x, q.y))
            except Exception:
                continue
        W, H = ct.get_map_width(), ct.get_map_height()
        stands = set()
        for a, b in N4:
            t = (S[0] + a, S[1] + b)
            if not (0 <= t[0] < W and 0 <= t[1] < H) or not ct.is_in_vision(Position(t[0], t[1])):
                continue
            if t in self.dsp or t in self.dln or not self.passable(ct, t[0], t[1], me_xy):
                continue
            bad = False
            if ebs:         # rule 5: a free tile in reach of both t and S that an enemy builder near it could spike
                for x in range(min(t[0], S[0]) - 1, max(t[0], S[0]) + 2):
                    for y in range(min(t[1], S[1]) - 1, max(t[1], S[1]) + 2):
                        X = (x, y)
                        if X == t or X == S or (x - t[0]) ** 2 + (y - t[1]) ** 2 > 2 or \
                                (x - S[0]) ** 2 + (y - S[1]) ** 2 > 2 or not (0 <= x < W and 0 <= y < H):
                            continue
                        xp = Position(x, y)
                        if not ct.is_in_vision(xp) or ct.get_tile_env(xp).name in ("WALL", "VOID") or \
                                ct.get_tile_building_id(xp) is not None:
                            continue
                        for c, d in N4:     # X's build tiles an enemy builder could stand on, `side` - 1 steps away
                            nx, ny = x + c, y + d
                            if (nx, ny) in (t, S) or not (0 <= nx < W and 0 <= ny < H):
                                continue
                            npos = Position(nx, ny)
                            if ct.is_in_vision(npos):
                                if ct.get_tile_env(npos).name in ("WALL", "VOID"):
                                    continue
                                nb = ct.get_tile_building_id(npos)
                                if nb is not None and ct.get_entity_type(nb) not in (EntityType.CONVEYOR,
                                                                                    EntityType.SPLITTER):
                                    continue
                            if any(abs(e[0] - nx) + abs(e[1] - ny) <= side - 1 for e in ebs):
                                bad = True
                                break
                        if bad:
                            break
                    if bad:
                        break
            if not bad:
                stands.add(t)
        if not stands:      # rule 3: no stand off the enemy spikes' reach and the side-spike tiles
            self.hban[S] = r + ban
            dl(self.cfg, ct, "throw.raid", "heal", "drop at=%d,%d why=nostand heals=%d" % (S[0], S[1], cur[2]))
            self.htgt = None
            return False
        if me_xy in stands:
            b = live[S]
            sp = Position(S[0], S[1])
            if ct.get_hp(b) < ct.get_max_hp(b) and ct.can_act() and ct.get_global_resources() >= 1 + hkeep and \
                    ct.can_heal(sp):
                ct.heal(sp)
                cur[2] += 1
                self.stats["heals"] = self.stats.get("heals", 0) + 1
                if cur[2] == 1:
                    dl(self.cfg, ct, "throw.raid", "heal", "act at=%d,%d hp=%d n=%d" % (S[0], S[1], ct.get_hp(b), n))
            return True
        res = self.step_to(ct, stands)
        if res == "nopath":
            self.hban[S] = r + ban
            dl(self.cfg, ct, "throw.raid", "heal", "drop at=%d,%d why=nopath heals=%d" % (S[0], S[1], cur[2]))
            self.htgt = None
            return False
        return True

    # ---- v133 throw.deny: barriers on / spikes beside the enemy's ore before its harvesters (module docstring)
    def deny_turn(self, ct, r, pos):
        """True when the turn is used (a deny build or the walk to its stand)."""
        r_end, left = self.deny
        if r > r_end:
            if self.stats.get("deny_r0", r) <= r_end:     # a raider born after r_end drops the list silently
                for t in left:
                    dl(self.cfg, ct, "throw.deny", "late", "at=%d,%d" % (t[1], t[2]))
            self.deny = None
            return False
        if "deny_r0" not in self.stats:
            self.stats["deny_r0"] = r
            if self.deny_gate and not self.deny_intruder(ct, r):
                self.deny = None
                return False
        if r < self.deny_from or (self.pit is not None and not ct.pit_separates(pos, self.home)):
            return False
        me_xy = (pos.x, pos.y)
        cand = []
        for i, t in enumerate(list(left)):
            kind, x, y = t[:3]
            if abs(x - pos.x) + abs(y - pos.y) > self.deny_near:
                continue
            tp = Position(x, y)
            if not ct.is_in_vision(tp):
                if len(t) > 3:      # out of sight: walk to its given stand anyway (deny_near beyond my vision)
                    st = tuple(t[3])
                    cand.append((abs(st[0] - pos.x) + abs(st[1] - pos.y), i, t))
                continue
            if ct.get_tile_building_id(tp) is not None:
                left.remove(t)
                dl(self.cfg, ct, "throw.deny", "taken", "at=%d,%d" % (x, y))
                continue
            if not self._free(ct, (x, y), me_xy):
                continue
            st = tuple(t[3]) if len(t) > 3 else (x, y)
            cand.append((abs(st[0] - pos.x) + abs(st[1] - pos.y), i, t))
        for _, _, t in sorted(cand):
            kind, x, y = t[:3]
            only = {tuple(t[3])} if len(t) > 3 else None
            k = "spike" if kind == "s" else "barrier"
            cost = ct.get_spike_cost() if k == "spike" else ct.get_barrier_cost()
            if ct.get_global_resources() < cost + self.deny_keep:
                return False
            n0 = self.stats.get("siege_" + k, 0)
            if self._place(ct, pos, (x, y), k, self.deny_keep, "deny", only):
                if self.stats.get("siege_" + k, 0) > n0:
                    left.remove(t)
                    dl(self.cfg, ct, "throw.deny", "build", "%s at=%d,%d" % (k, x, y))
                return True
            if only is not None:
                continue        # its one stand is held or out of reach now: try again next turn (late at r_end)
            left.remove(t)
            dl(self.cfg, ct, "throw.deny", "skip", "at=%d,%d" % (x, y))
        if not left:
            self.deny = None
        return False

    def deny_intruder(self, ct, r):
        """v133 deny_gate (r_by[, "spike"]): at my first turn (no later than r_by) I see an enemy builder or turret (with
        "spike": an enemy spike) on my side of
        the pit (on a map without a pit: on my half). TF lands its r0 builder beside my core at r8 and spikes at r9 on
        sognefjord (every server game since v83, docs/build-v122); the test opponents and my own mirror do not.
        Mark: dl throw.deny gate open|off."""
        r_by = self.deny_gate[0]
        kinds = (EntityType.SPIKE,) if "spike" in self.deny_gate[1:] else (
            EntityType.BUILDER_BOT, EntityType.SPIKE, EntityType.LAUNCHER, EntityType.GUNNER, EntityType.SENTINEL)
        me = ct.get_team()
        hit = None
        if r <= r_by:
            for eid in ct.get_nearby_entities():
                try:
                    if ct.get_team(eid) == me or ct.get_entity_type(eid) not in kinds:
                        continue
                    q = ct.get_position(eid)
                    if self.pit is not None:
                        mine = not ct.pit_separates(q, self.home)
                    else:
                        mine = abs(q.x - self.home.x) + abs(q.y - self.home.y) < \
                            abs(q.x - self.E[0]) + abs(q.y - self.E[1])
                    if mine:
                        hit = (q.x, q.y)
                        break
                except Exception:
                    continue
        dl(self.cfg, ct, "throw.deny", "gate", ("open at=%d,%d" % hit) if hit else "off")
        return hit is not None

    # ---- v109 throw.hop: the raider's side of the launcher hop (module docstring; HopLauncher throws)
    def hop_turn(self, ct, r, pos):
        """True when the turn is used (a hop launcher built, the wait beside it, or a step toward the enemy)."""
        P = (pos.x, pos.y)
        E = self.E
        keep, land_min = self.hop
        if self.hop_wait is not None:
            r0, P0 = self.hop_wait
            if P != P0:
                self.hop_wait = None
                self.stats["hops"] = self.stats.get("hops", 0) + 1
                dl(self.cfg, ct, "throw.hop", "land", "at=%d,%d d=%d" % (P[0], P[1], cheb_block(P[0], P[1], E)))
            elif r - r0 <= 2:
                return True
            else:
                self.hop_wait = None
                self.hop_fail[P] = r
        d0 = cheb_block(P[0], P[1], E)
        if d0 < land_min + 3 and not in_pit(self.pit, P[0], P[1]) and \
                (self.pit is None or ct.pit_separates(Position(P[0], P[1]), self.home)):
            self.hop_on = False
            dl(self.cfg, ct, "throw.hop", "stop", "at=%d,%d d=%d hops=%d" % (P[0], P[1], d0, self.stats.get("hops", 0)))
            return False
        cost = ct.get_launcher_cost()
        if (P[0] + P[1]) % 2 == 1 and r - self.hop_fail.get(P, -99) > 6 and ct.can_act() and \
                ct.get_global_resources() >= cost + keep:      # the Ti first: hop_pick is the costly part of a turn
            L = self.hop_pick(ct, P, d0, land_min)
            if L is not None:
                lp = Position(L[0], L[1])
                if ct.can_build_launcher(lp) and not world_econ.hold(self, ct, "throw_lau", cost):
                    ct.build_launcher(lp)
                    self.hop_wait = (r, P)
                    dl(self.cfg, ct, "throw.hop", "build", "at=%d,%d d=%d" % (L[0], L[1], d0))
                    return True
        return self.hop_walk(ct, P)

    def hop_pick(self, ct, P, d0, land_min):
        """The orthogonal neighbour to build my hop launcher on: the one whose throw (r2 26 from it) can land nearest
        the enemy core block (Chebyshev >= land_min; unseen tiles count as free, pit tiles never), at least 3 nearer
        than I stand. None when no neighbour gains 3."""
        W, H = ct.get_map_width(), ct.get_map_height()
        E = self.E
        wide = wide_pit(ct)
        best = None
        for a, b in N4:
            L = (P[0] + a, P[1] + b)
            try:
                if not ct.can_build_launcher(Position(L[0], L[1])):
                    continue
            except Exception:
                continue
            cands = []
            for x in range(L[0] - 5, L[0] + 6):
                for y in range(L[1] - 5, L[1] + 6):
                    if (x - L[0]) ** 2 + (y - L[1]) ** 2 > 26 or not (0 <= x < W and 0 <= y < H) or in_pit(self.pit, x, y):
                        continue
                    d = cheb_block(x, y, E)
                    if d >= land_min:
                        cands.append((d + ((x + y) % 2 == 0), x, y))
            cands.sort()
            est = None
            for k, x, y in cands:       # nearest first: the first free one is this neighbour's estimate
                if best is not None and k > best[0][0]:
                    break
                if (x, y) in self.dsp or (x, y) in self.dln:
                    continue
                t = Position(x, y)
                try:
                    if wide and ct.pit_separates(Position(P[0], P[1]), t):
                        continue
                    if ct.is_in_vision(t):
                        if ct.get_tile_env(t).name in ("WALL", "VOID") or ct.get_tile_builder_bot_id(t) is not None:
                            continue
                        bid = ct.get_tile_building_id(t)
                        if bid is not None and ct.get_entity_type(bid) not in (EntityType.CONVEYOR, EntityType.SPLITTER):
                            continue
                except Exception:
                    continue
                est = k
                break
            if est is None or est > d0 - 3:
                continue
            key = (est, -(a * (E[0] - P[0]) + b * (E[1] - P[1])), L)
            if best is None or key < best[0]:
                best = (key, L)
        return best[1] if best else None

    def hop_walk(self, ct, P):
        """One step toward the reachable tile nearest the enemy core block. A BFS over the tiles I can walk (unseen ones
        free; the pit and walls stop it; at most HOP_BFS_CAP tiles) gives that tile and the path to it; the path is
        walked step by step and searched again when a step is blocked, I stand at its end, or 8 rounds passed (one search
        per turn at most). True when the turn is used (a step or a wait)."""
        if ct.get_move_cooldown() > 0:
            return True
        r = ct.get_current_round()
        path = self.stats.get("hw_path")
        if path and path[0] == P:
            path = path[1:]
        if not path or r >= self.stats.get("hw_r", 0) + 8 or \
                not self.passable(ct, path[0][0], path[0][1], P) or abs(path[0][0] - P[0]) + abs(path[0][1] - P[1]) != 1:
            E = self.E
            prev = {P: None}
            q = [P]
            i = 0
            best = (cheb_block(P[0], P[1], E), 0, P)
            dist = {P: 0}
            if self.avoid:
                self.dmode = 1
            while i < len(q) and i < HOP_BFS_CAP:
                c = q[i]
                i += 1
                k = (cheb_block(c[0], c[1], E), dist[c], c)
                if k < best:
                    best = k
                for a, b in N4:
                    n = (c[0] + a, c[1] + b)
                    if n in prev or in_pit(self.pit, n[0], n[1]) or not self.passable(ct, n[0], n[1], P):
                        continue
                    prev[n] = c
                    dist[n] = dist[c] + 1
                    q.append(n)
            self.dmode = 0
            n = best[2]
            path = []
            while n != P:
                path.append(n)
                n = prev[n]
            path.reverse()
            self.stats["hw_r"] = r
        self.stats["hw_path"] = path
        if not path:
            return True
        d = Position(P[0], P[1]).cardinal_direction_to(Position(path[0][0], path[0][1]))
        if ct.can_move(d) and mines.step_guard(ct, d):
            ct.move(d)
            self.stats["hw_path"] = path[1:]
        else:
            self.stats["hw_path"] = None
        return True

    # ---- v98 throw.siege: the landed raider works the enemy core's ring (O(1) vs Clankers, 48a73b2b g1)
    def entrances(self):
        E = self.E
        return ((E[0] - 1, E[1]), (E[0] - 1, E[1] + 1), (E[0] + 2, E[1]), (E[0] + 2, E[1] + 1),
                (E[0], E[1] - 1), (E[0] + 1, E[1] - 1), (E[0], E[1] + 2), (E[0] + 1, E[1] + 2))

    def _free(self, ct, s, me_xy):
        W, H = ct.get_map_width(), ct.get_map_height()
        if not (0 <= s[0] < W and 0 <= s[1] < H):
            return False
        sp = Position(s[0], s[1])
        if not ct.is_in_vision(sp) or ct.get_tile_building_id(sp) is not None:
            return False
        if ct.get_tile_builder_bot_id(sp) is not None and s != me_xy:
            return False
        return True

    def _place(self, ct, pos, s, kind, keep, why, only=None):
        """Walk to an orthogonal stand of s and build kind (spike / barrier) there. True when the turn is used.
        only: the stands allowed (v133 deny), else any orthogonal neighbour."""
        sp = Position(s[0], s[1])
        stands = {(s[0] + a, s[1] + b) for a, b in N4 if self.passable(ct, s[0] + a, s[1] + b, (pos.x, pos.y))}
        if only is not None:
            stands &= only
        if self.avoid:      # v109 avoid: no stand in an enemy spike's reach or a turret line
            stands = {t for t in stands if t not in self.dsp and t not in self.dln}
        if (pos.x, pos.y) in stands:
            if kind == "spike":
                cost, can, do = ct.get_spike_cost(), ct.can_build_spike, ct.build_spike
            else:
                cost, can, do = ct.get_barrier_cost(), ct.can_build_barrier, ct.build_barrier
            if ct.can_act() and ct.get_global_resources() >= cost + keep and can(sp) and \
                    not world_econ.hold(self, ct, "throw_spike", cost):
                do(sp)
                self.stats["siege_" + kind] = self.stats.get("siege_" + kind, 0) + 1
                if (self.heal or self.side) and kind == "spike":
                    self.own.add(tuple(s))
                dl(self.cfg, ct, "throw.siege", kind, "at=%d,%d d=%d %s" % (s[0], s[1], self.cheb_core(*s), why))
            elif self.nostall and ct.get_global_resources() < cost + keep:
                return False        # v109 nostall: short of Ti, go on to the cheaper jobs
            return True
        if not stands:
            return False
        return self.step_to(ct, stands) in ("moved", "wait", "blocked")

    def hold_turn(self, ct, pos, r):
        """v122 commit, broke (the stock pays not even a barrier + keep): no walk to a build site. Off a danger tile I
        stand on a free Ti ore tile of the enemy's within Chebyshev 3 of its core (its harvester cannot be rebuilt
        under me) when one is reachable off the danger tiles, else I stay; on a danger tile I step to the ring.
        Mark: dl throw.raid broke (once per spell)."""
        me_xy = (pos.x, pos.y)
        if self.broke_r is None:
            self.broke_r = r
            dl(self.cfg, ct, "throw.raid", "broke", "at=%d,%d ti=%d" % (me_xy[0], me_xy[1], ct.get_global_resources()))
        E = self.E
        if me_xy in self.dsp or me_xy in self.dln:
            W, H = ct.get_map_width(), ct.get_map_height()
            goals = {(E[0] + a, E[1] + b) for a in range(-3, 5) for b in range(-3, 5)
                     if self.cheb_core(E[0] + a, E[1] + b) == 3 and 0 <= E[0] + a < W and 0 <= E[1] + b < H
                     and (E[0] + a, E[1] + b) not in self.dsp and (E[0] + a, E[1] + b) not in self.dln}
            if goals:
                self.step_to(ct, goals)
            return
        if ct.get_tile_env(pos).name == "ORE_TITANIUM" and self.cheb_core(*me_xy) <= 3:
            return
        ore = set()
        for a in range(-3, 5):
            for b in range(-3, 5):
                t = (E[0] + a, E[1] + b)
                if 1 <= self.cheb_core(*t) <= 3 and t not in self.dsp and t not in self.dln and \
                        self.ban.get(t, -1) < r and self._free(ct, t, me_xy) and \
                        ct.get_tile_env(Position(t[0], t[1])).name == "ORE_TITANIUM":
                    ore.add(t)
        if ore and self.step_to(ct, ore) == "nopath":
            for t in ore:
                self.ban[t] = r + 20

    def siege_turn(self, ct, pos, keep):
        dmax, bar, hvd = self.siege
        me = ct.get_team()
        me_xy = (pos.x, pos.y)
        r = ct.get_current_round()
        can_sp = True
        if self.commit:
            # v122 commit (module docstring): keep walking to the job I picked until it is built, gone, unaffordable or
            # 25 rounds old; a job I cannot reach is not picked again for 15 rounds; broke: hold_turn, no walk.
            ti = ct.get_global_resources()
            can_sp = ti >= ct.get_spike_cost() + keep
            can_bar = ti >= ct.get_barrier_cost() + keep
            if self.job is not None:
                kind, s, r0 = self.job
                n0 = self.stats.get("siege_" + kind, 0)
                if r - r0 <= 25 and self._free(ct, s, me_xy) and (can_sp if kind == "spike" else can_bar) and \
                        self._place(ct, pos, s, kind, keep, "job"):
                    if self.stats.get("siege_" + kind, 0) > n0:
                        self.job = None
                    return
                self.ban[s] = r + 15
                self.job = None
            if not can_bar:
                self.hold_turn(ct, pos, r)
                return
            self.broke_r = None

        def place(s, kind, why):
            if self.commit and self.ban.get(s, -1) >= r:
                return False
            n0 = self.stats.get("siege_" + kind, 0)
            if self._place(ct, pos, s, kind, keep, why):
                if self.commit and self.stats.get("siege_" + kind, 0) == n0:
                    self.job = (kind, s, r)
                return True
            if self.commit and (self.stats.get("bfs_r") != r or self.stats.get("bfs_n", 0) < BFS_TURN):
                self.ban[s] = r + 15    # (not when this turn's search budget ran out: that says nothing of s)
            return False
        lines, hv, mine_sp = set(), set(), set()
        for bid in ct.get_nearby_buildings():
            k = ct.get_entity_type(bid)
            q = ct.get_position(bid)
            if ct.get_team(bid) != me:
                if k in LINE:
                    lines.add((q.x, q.y))
                    if k == EntityType.HARVESTER and self.cheb_core(q.x, q.y) <= hvd:
                        hv.add((q.x, q.y))
            elif k == EntityType.SPIKE:
                mine_sp.add((q.x, q.y))
        ent = self.entrances()
        covered = {(a[0] + dx, a[1] + dy) for a in mine_sp for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
        cand = set()
        E = self.E
        for a in range(-dmax - 1, dmax + 3):
            for b in range(-dmax - 1, dmax + 3):
                s = (E[0] + a, E[1] + b)
                if 2 <= self.cheb_core(*s) <= dmax + 1:
                    cand.add(s)
        if bar == 2:        # O(1) (48a73b2b g1 r74/r83, 0c420e6e g5 r80/r82): a barrier on the core-side ore first
            ore = []
            for a in range(-3, 5):
                for b in range(-3, 5):
                    t = (E[0] + a, E[1] + b)
                    if 1 <= self.cheb_core(*t) <= 3 and self._free(ct, t, me_xy) and \
                            ct.get_tile_env(Position(t[0], t[1])).name == "ORE_TITANIUM":
                        ore.append((abs(t[0] - pos.x) + abs(t[1] - pos.y), t))
            for _, t in sorted(ore):
                if place(t, "barrier", "ore"):
                    return
        best = None
        for s in cand:
            d = self.cheb_core(*s)
            if self.commit and (not can_sp or self.ban.get(s, -1) >= r):
                continue                # v122 commit: no spike walk short of a spike's Ti; given-up targets wait
            if not self._free(ct, s, me_xy) or ct.get_tile_env(Position(s[0], s[1])).name != "EMPTY":
                continue
            nb = [(s[0] + ex, s[1] + ey) for ex, ey in N8]
            nh = sum(1 for t in nb if t in hv)
            if d > dmax and not nh:
                continue
            sc = 3 * nh + 2 * sum(1 for t in nb if t in lines) + sum(1 for t in nb if t in ent and t not in covered)
            if sc <= 0:
                continue
            key = (-sc, d, abs(s[0] - pos.x) + abs(s[1] - pos.y), s)
            if best is None or key < best[0]:
                best = (key, s)
        if best is not None and place(best[1], "spike", "sc=%d" % -best[0][0]):
            return
        if bar:
            bt = []
            for t in ent:
                if self._free(ct, t, me_xy) and ct.get_tile_env(Position(t[0], t[1])).name == "EMPTY":
                    bt.append((0, abs(t[0] - pos.x) + abs(t[1] - pos.y), t))
            for a in range(-3, 5):
                for b in range(-3, 5):
                    t = (E[0] + a, E[1] + b)
                    if 1 <= self.cheb_core(*t) <= 3 and self._free(ct, t, me_xy) and \
                            ct.get_tile_env(Position(t[0], t[1])).name == "ORE_TITANIUM":
                        bt.append((1, abs(t[0] - pos.x) + abs(t[1] - pos.y), t))
            for _, _, t in sorted(bt):
                if place(t, "barrier", "ent" if t in ent else "ore"):
                    return
        W, H = ct.get_map_width(), ct.get_map_height()
        goals = {(E[0] + a, E[1] + b) for a in range(-3, 5) for b in range(-3, 5)
                 if self.cheb_core(E[0] + a, E[1] + b) == 3 and 0 <= E[0] + a < W and 0 <= E[1] + b < H}
        if me_xy not in goals:
            self.step_to(ct, goals)
        elif not self.stats.get("waited"):
            self.stats["waited"] = 1
            dl(self.cfg, ct, "throw.siege", "wait", "at=%d,%d" % me_xy)
