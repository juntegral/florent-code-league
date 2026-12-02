"""front.guard (v143, docs/build-v143-sognefjord-a-fable-2026-12-02.md; params.py "fguard"): one builder of mine, born
in the first round and outside the race order, that walls the empty tiles beside my core-side harvesters and answers
the first enemy builder that comes to my core-side lines, then self-destructs.

Why (user review F1 2026-12-02 11:xx UTC, docs/RULINGS.md; verified in docs/review-f1-sognefjord-a-fable-2026-12-02.md):
sognefjord A vs Fable Maximus is 0-13 on the server. My first two builders play a copy of Fable's own seat-A opening
(race.sched) until r70 and a scripted builder does not react; while the order runs the core spawns nothing else, so
434-444 Ti lie idle r2-r11. Fable's r0 builder lands r8 around (14..16, 9..13), walks to (9,11) r18-20, digs my mine
(8,11) out, spikes (7,11) r23-25 - the only empty tile beside both my core-side harvesters (6,11)/(6,12) (the order
walls it at r29-32) - then (6,9), (6,10), kills both harvesters (r32/r40), and they are never rebuilt. My home builders
(born r18/r19) heal harvesters; mines.react / land.intercept never arm for it; the first counter-spike is r38-r84.
The user: early Ti has almost no late effect - spend it on a builder; wall (7,11)/(7,12) or mine the empty tiles beside
my harvesters; "처음만 막으면 될것 같아" (Fable sends one rusher: stop the first one); remove a spike that killed a
harvester first, then rebuild; do not leave enemy walls on my line tiles.

What (setting (R, s, walls, zone, cap, wait_by, quiet, by), one seat's MAPCFG cell only):
- Hook (the core, before its own turn): at round R it spawns one builder on ring tile s when s is free and the stock pays
  the builder (DL front.guard spawn). Nothing else of the core changes.
- The builder whose first turn is R or R + 1 on s is the guard (Guard). It never takes a worker number and sends no
  reports; it never stands, two rounds ahead, on a tile my race order moves to or builds on, and never builds on a tile
  the order still uses (a race builder waits on a blocked step, STUCK rounds). Each turn, the first that applies:
  1. counter: an enemy spike I see with one of my front pieces (my harvester / conveyor / splitter / barrier within
     Chebyshev FRONT of my core block, or the tile of a front harvester of mine that is gone) within its reach
     (Chebyshev 1). No spike of mine beside it: my spike on a free tile beside it that reaches the most of its heal
     tiles (its passable orthogonal neighbours - a builder heals only those) and of the enemy builders by it, built from
     a stand out of every enemy spike's reach when there is one (DL front.guard counter). My spike there: heal it when
     hurt (DL front.guard heal), else attack the enemy spike from a stand beside it while my HP > one strike (DL
     front.guard attack): 12 / 4 rounds from my spike + 2 / round from me against its healer's 4 / round.
  2. intercept: an enemy builder I see within Chebyshev `zone` of a front piece, standing on the tile it stood on in my
     last turn (it stopped to dig a mine, build or heal: a spike beside a walker strikes it once at most) (zone 3: an enemy builder must stand
     within Chebyshev 2 of a piece to build a spike that reaches it - build range orthogonal 1, spike reach 1 - so 3 is
     the step before it can). No spike of mine reaches it: my spike on a free tile beside it that reaches the most
     tiles from which an enemy builder could build such a spike (passable, Chebyshev 2 of a front piece); a spike
     strikes every enemy bot on its 8 neighbours for 12 every 4 rounds and a builder cannot heal itself, so a builder
     that stays beside it dies in 4 strikes (DL front.guard spike). My spike reaches it: heal my hurt spikes by it.
     No stock for a spike: heal a hurt mine of mine orthogonally beside it (it digs the mine: 2 a hit vs 5 HP, my heal
     +4 a round for 1 Ti), so it cannot clear its way (DL front.guard heal ... mine).
  3. rebuild: a front harvester of mine is gone, its ore is free and no enemy spike reaches it: build it again; an
     enemy building (not a spike) on a tile where a front piece of mine stood: attack it (DL front.guard rebuild /
     attack).
  4. walls: each tile of `walls` (here (7,12), (7,11): the only empty tiles within spike reach of the core-side
     harvesters' ores that my line does not use; the v140 order walls them at r20 / r29-32, Fable spikes (7,11) at
     r23-25) gets my barrier as soon as the order no longer stands on it (DL front.guard wall). The order's own barrier
     on such a tile then counts as done (race_sched: built_already) instead of waiting STUCK rounds. With race.alt
     "v143w" (race_sched_v143) the order itself walls them at r8 / r10, and this list is the fallback for an order that
     could not (a builder landed on the tile, builder 0 late).
  race_sched also walks round a spike of mine on a later step of the order (RaceBuilder.reroute_turn own=True: my
  spikes only, no enemy threat read) - a race builder otherwise waits STUCK rounds on each blocked step.
  5. else stay, stepping off a tile the order will use within two rounds.
  At most `cap` spikes. It ends (self-destructs: its +20 % cost scale goes, DL front.guard end) when no enemy builder
  has come by round wait_by ("none"), when `quiet` rounds passed with nothing for it after it saw one ("quiet"), or at
  round `by` ("time"). The end mark is printed the turn before (a unit's output of the turn it self-destructs is not
  kept in the replay; "... next"); a later mark of the guard means that end did not come.
Marks: DL front.guard spawn / wall / spike / counter / heal / attack / rebuild / see (the first intruder) / end.

v145 (docs/build-v145-front-defense-2026-12-02.md): front.auto (a dict of options, AUTO) is the same guard with no listed
tiles: the core spawns it (Hook.auto_spawn) on a scripted seat in rounds 0..until when the script spawns nothing that
round and the stock pays a builder + reserve, on a free ring tile the script does not use then, nearest the map centre
first, and names its id XOR GMAGIC in S_NEWID (make_unit). It also blocks a walking intruder (my mine on its next tile
when I stand beside it, else it stands by it: DL front.guard mine / shadow) and attacks an enemy barrier on my core ring,
an ore or beside my line; its intruder spikes / mines / fills leave `keep` Ti to the economy. front.fill n (with either
guard): my barrier on up to n empty tiles within Chebyshev 1 (diagonals too) of a core-side harvester that delivers, not
an ore's outlet, not the ring, not the order's tiles, never cutting the walk round it (DL front.guard fill)."""
from fcode import EntityType, Environment, Position

import comms
import mines
import race_sched
from run_dlog import dl

GMAGIC = 0x6A4D0145  # v145 front.auto: the core names the guard's id XOR GMAGIC in S_NEWID (enddump has its own MAGIC)
ORE = (Environment.ORE_TITANIUM, Environment.ORE_VOLTIUM)
LINE = (EntityType.CONVEYOR, EntityType.SPLITTER, EntityType.CORE)
AUTO = {"n": 1, "scripted": True, "keep": 60, "gap": 3, "until": 30, "reserve": 100, "zone": 3, "cap": 4, "mines": 2,
        "wait_by": 80, "quiet": 15, "by": 250}
N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
N8 = tuple((dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy)
FRONT = 6           # Chebyshev from my core block: the core-side pieces (the counts' radius, run143.py)
LAG = 3             # rounds an order op may run late and still be ahead (the order waits on a blocked action)
AHEAD = 2           # rounds ahead the guard keeps off the order's tiles
BFS_CAP = 400
PIECES = (EntityType.HARVESTER, EntityType.CONVEYOR, EntityType.SPLITTER, EntityType.BARRIER)


def seat(cfg):
    v = cfg["front"]["guard"]
    fill = cfg["front"]["fill"]
    if not v:
        a = cfg["front"]["auto"]
        if a is False or a is None:
            return None
        o = dict(AUTO, **(a if isinstance(a, dict) else {}))
        # v145 front.auto: no listed tiles; the spawn round and tile are the core's choice (Hook.auto_spawn)
        return {"R": None, "s": None, "walls": [], "zone": o["zone"], "cap": o["cap"], "wait_by": o["wait_by"],
                "quiet": o["quiet"], "by": o["by"], "auto": o, "fill": fill, "mines": o["mines"]}
    R, s, walls, zone, cap, wait_by, quiet, by = v[:8]
    return {"R": R, "s": tuple(s), "walls": [tuple(w) for w in walls], "zone": zone, "cap": cap,
            "wait_by": wait_by, "quiet": quiet, "by": by, "auto": None, "fill": fill, "mines": 0}


TAKE = (EntityType.MINE, EntityType.BARRIER)    # order builds a guard's spike may take the tile of (not its line)


def built_already(cfg, ct, et, p):
    """race_sched: True when front.guard is on and my building already holds p for the order's build of kind et: the
    same kind (the guard's wall), or a spike of mine on the tile of an order mine / barrier (the guard's spike there
    does that tile's defence): the order's build counts as done instead of waiting STUCK rounds."""
    if not cfg["front"]["guard"] and cfg["front"]["auto"] is False:
        return False
    try:
        i = ct.get_tile_building_id(p)
        if i is None or ct.get_team(i) != ct.get_team():
            return False
        k = ct.get_entity_type(i)
        return k == et or (k == EntityType.SPIKE and et in TAKE)
    except Exception:
        return False


def make_unit(ct, cfg, make_fallback):
    st = seat(cfg)
    if st is None or ct.get_entity_type() != EntityType.BUILDER_BOT:
        return None
    if st["auto"] is not None:
        try:
            if ct.read_store(comms.S_NEWID) == (ct.get_id() ^ GMAGIC) & comms.M32:
                return Guard(ct, cfg, st)
        except Exception:
            pass
        return None
    r = ct.get_current_round()
    p = ct.get_position()
    if st["R"] <= r <= st["R"] + 1 and (p.x, p.y) == st["s"]:
        return Guard(ct, cfg, st)
    return None


def _core_inner(u):
    """The scripted core under the hooks (pocket / throw.raid wrappers keep it as .inner)."""
    for _ in range(8):
        if u is None:
            return None
        if isinstance(u, race_sched.RaceCore) or "sched_on" in u.__dict__:
            return u
        u = u.__dict__.get("inner")
    return None


class Hook:
    """The core: the guard's spawn at round R, then the core's own turn."""

    def __init__(self, inner, ct, cfg):
        self.inner = inner
        self.cfg = cfg
        self.st = seat(cfg)
        self.spawned = 0          # v145 front.auto: guards spawned (at most n, gap rounds apart)
        self.next_r = 0
        self.use = {}
        self.ring = []          # v145 front.auto: ring tiles the guard may be born on, best first
        if self.st is not None and self.st["auto"] is not None:
            try:
                self.ring = self.auto_ring(ct)
            except Exception:
                self.ring = []

    def __getattr__(self, k):
        return getattr(self.__dict__["inner"], k)

    def auto_ring(self, ct):
        """Ring tiles of my core (Chebyshev 1 of its 2x2 block) that no script spawns on, the tile nearest the map centre
        first (the side the enemy comes from); self.use = the script's walk / build tiles -> rounds (a tile in use
        within a few rounds of the spawn is passed over in auto_spawn)."""
        p = ct.get_position()
        cx, cy = p.x, p.y
        W, H = ct.get_map_width(), ct.get_map_height()
        busy = set()
        self.use = {}
        try:
            name = self.cfg["race"]["sched"]
            o = race_sched.seat_for_cfg(self.cfg, name, cx, cy) if name else None
        except Exception:
            o = None
        if o:
            for _r, x, y in o["spawns"]:
                busy.add((x, y))
            for ops in o["ops"].values():
                for a in race_sched._expand(ops):
                    if a[0] == "m":
                        self.use.setdefault((a[2], a[3]), []).append(a[1])
                    elif a[0] == "b":
                        self.use.setdefault((a[3], a[4]), []).append(a[1])
        out = []
        for x in range(cx - 1, cx + 3):
            for y in range(cy - 1, cy + 3):
                if cx <= x <= cx + 1 and cy <= y <= cy + 1:
                    continue
                if not (0 <= x < W and 0 <= y < H) or (x, y) in busy:
                    continue
                out.append(((x - (W - 1) / 2.0) ** 2 + (y - (H - 1) / 2.0) ** 2, (x, y)))
        out.sort()
        return [t for _d, t in out]

    def auto_spawn(self, ct, r):
        """v145 front.auto: the guard's spawn (once a game): rounds 0..until, no script spawn due this round, the stock
        pays a builder + reserve, a ring tile is free."""
        a = self.st["auto"]
        if self.spawned >= a["n"] or r > a["until"] or r < self.next_r:
            return
        u = _core_inner(self.inner)
        if isinstance(u, race_sched.RaceCore) and u.fb is None:
            sp = u.seat["spawns"]
            if u.next < len(sp) and sp[u.next][0] <= r:
                return          # the order's spawn is due: it goes first
        elif u is not None and u.__dict__.get("sched_on") and u.__dict__.get("sched"):
            if any(sr == r for sr, _x, _y in u.sched["spawns"]):
                return
        elif a["scripted"]:
            return              # a normal core spends its own stock on builders: only a scripted core's stock lies idle
        cost = ct.get_builder_bot_cost()
        ti = ct.get_global_resources()
        if ti < cost + a["reserve"]:
            return
        for t in self.ring:
            if any(r - LAG <= ru <= r + 2 * AHEAD for ru in self.use.get(t, ())):
                continue            # the script walks or builds there now
            q = Position(t[0], t[1])
            try:
                if not ct.can_spawn(q):
                    continue
                nid = ct.spawn_builder(q)
            except Exception:
                continue
            ct.write_store(comms.S_NEWID, (nid ^ GMAGIC) & comms.M32)
            self.spawned += 1
            self.next_r = r + a["gap"]
            dl(self.cfg, ct, "front.guard", "spawn", "auto at=%d,%d ti=%d" % (t[0], t[1], ti), t)
            return

    def turn(self, ct):
        st = self.st
        if st is not None and st["auto"] is not None:
            try:
                self.auto_spawn(ct, ct.get_current_round())
            except Exception:
                pass
        elif st is not None and ct.get_current_round() == st["R"]:
            try:
                q = Position(st["s"][0], st["s"][1])
                if ct.get_global_resources() >= ct.get_builder_bot_cost() and ct.can_spawn(q):
                    ct.spawn_builder(q)
                    dl(self.cfg, ct, "front.guard", "spawn", "at=%d,%d ti=%d" % (q.x, q.y, ct.get_global_resources()),
                       st["s"])
            except Exception:
                pass
        self.inner.turn(ct)


def _cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


class Guard:
    num = None          # run_dlog: no worker number

    def __init__(self, ct, cfg, st):
        self.cfg = cfg
        self.st = st
        self.start_round = ct.get_current_round()
        self.W, self.H = ct.get_map_width(), ct.get_map_height()
        self.stats = {}
        self.n_mines = 0
        self.env = {}           # (x, y) -> Environment seen
        self.bld = {}           # (x, y) -> (team is mine, EntityType) of the buildings last seen there
        self.front = {}         # (x, y) -> EntityType of my front pieces ever seen (kept when gone: rebuild / walls)
        self.harv = set()       # tiles of front harvesters of mine ever seen
        self.n_sp = 0           # spikes built
        self.seen = None        # round of the first intruder
        self.busy = None        # last round with something for the guard to do (an intruder or a hitting spike)
        self.core = None
        self.moves = {}         # order: tile -> rounds a race builder steps there
        self.builds = {}        # order: tile -> round a race builder builds there
        self.done = set()       # walls built
        self.fill_bad = set()   # v145 front.fill: tiles it could not reach
        self.keep = st["auto"]["keep"] if st.get("auto") else 0   # v145: Ti the intercept / fill / mine leave
        self.prev, self.prev_r = set(), -9
        try:
            me = ct.get_team()
            for i in ct.get_nearby_buildings():
                if ct.get_entity_type(i) == EntityType.CORE and ct.get_team(i) == me:
                    q = ct.get_position(i)
                    self.core = (q.x, q.y)
        except Exception:
            pass
        if self.core is not None:
            try:
                o = race_sched.seat_for_cfg(cfg, cfg["race"]["sched"], self.core[0], self.core[1]) \
                    if cfg["race"]["sched"] else None
            except Exception:
                o = None
            if o:
                for ops in o["ops"].values():
                    for a in race_sched._expand(ops):
                        if a[0] == "m":
                            self.moves.setdefault((a[2], a[3]), []).append(a[1])
                        elif a[0] == "b":
                            self.builds.setdefault((a[3], a[4]), []).append((a[1], a[2]))

    def reset_soft(self):
        pass

    # ------------------------------------------------------------------ sight
    def core_d(self, t):
        c = self.core
        dx = max(c[0] - t[0], t[0] - c[0] - 1, 0)
        dy = max(c[1] - t[1], t[1] - c[1] - 1, 0)
        return max(dx, dy)

    def sense(self, ct):
        me = ct.get_team()
        self.en_b = []          # enemy builder tiles
        self.en_sp = []         # enemy spike tiles
        self.en_bld = {}        # enemy building tiles -> type
        self.my_sp = {}         # my spike tiles -> (hp, max)
        self.my_mine = {}       # my mine tiles -> (hp, max)
        self.bots = set()       # tiles with any builder
        for P in ct.get_nearby_tiles():
            t = (P.x, P.y)
            try:
                self.env[t] = ct.get_tile_env(P)
            except Exception:
                pass
            if t in self.bld:
                del self.bld[t]
        for i in ct.get_nearby_buildings():
            q = ct.get_position(i)
            t = (q.x, q.y)
            et = ct.get_entity_type(i)
            mine = ct.get_team(i) == me
            self.bld[t] = (mine, et)
            if mine:
                if et == EntityType.SPIKE:
                    self.my_sp[t] = (ct.get_hp(i), ct.get_max_hp(i))
                elif et == EntityType.MINE:
                    self.my_mine[t] = (ct.get_hp(i), ct.get_max_hp(i))
                elif et in PIECES and self.core is not None and self.core_d(t) <= FRONT:
                    self.front[t] = et
                    if et == EntityType.HARVESTER:
                        self.harv.add(t)
            else:
                self.en_bld[t] = et
                if et == EntityType.SPIKE:
                    self.en_sp.append(t)
        for u in ct.get_nearby_units():
            if ct.get_entity_type(u) != EntityType.BUILDER_BOT:
                continue
            q = ct.get_position(u)
            self.bots.add((q.x, q.y))
            if ct.get_team(u) != me:
                self.en_b.append((q.x, q.y))

    def standing(self):
        """Front pieces of mine standing now (as last seen)."""
        return [t for t, et in self.front.items() if self.bld.get(t, (None, None)) == (True, et)]

    # ------------------------------------------------------------------ tiles
    def inb(self, t):
        return 0 <= t[0] < self.W and 0 <= t[1] < self.H

    def walkable(self, ct, t):
        if not self.inb(t):
            return False
        P = Position(t[0], t[1])
        try:
            if ct.is_in_vision(P):
                return ct.is_tile_passable(P)
        except Exception:
            return False
        e = self.env.get(t)
        if e is not None and e not in (Environment.EMPTY, Environment.ORE_TITANIUM, Environment.ORE_VOLTIUM):
            return False
        b = self.bld.get(t)
        return b is None or b[1] in (EntityType.CONVEYOR, EntityType.SPLITTER)

    def order_soon(self, t, r):
        """The order steps on or builds on t within AHEAD rounds (or is up to LAG rounds late on it)."""
        if any(r - LAG <= rr <= r + AHEAD for rr in self.moves.get(t, ())):
            return True
        return any(r - LAG <= rb <= r + AHEAD for rb, _k in self.builds.get(t, ()))

    def order_builds(self, t, r, kind=None):
        """The order still builds a piece of its line on t (a build of `kind` there does not count: the guard builds
        the same; nor a mine / barrier when kind is "spike": built_already makes those done)."""
        for rb, k in self.builds.get(t, ()):
            if rb < r - LAG or k == kind or (kind == "spike" and k in ("mine", "barrier")):
                continue
            return True
        return False

    def order_steps(self, t, r):
        """The order still steps on t (a step now or later; a later step round a building of mine is the reroute's)."""
        return any(rr >= r - LAG for rr in self.moves.get(t, ()))

    def free_spot(self, ct, t, r):
        """A tile my spike / barrier may go on: in sight, empty (no building, no bot), plain ground, not my core block,
        not a tile the order still uses."""
        if not self.inb(t) or self.order_builds(t, r, "spike") or self.order_soon(t, r):
            return False
        c = self.core
        if c is not None and c[0] <= t[0] <= c[0] + 1 and c[1] <= t[1] <= c[1] + 1:
            return False
        P = Position(t[0], t[1])
        try:
            if not ct.is_in_vision(P) or not ct.is_tile_empty(P) or ct.get_tile_builder_bot_id(P) is not None:
                return False
            return ct.get_tile_env(P) == Environment.EMPTY
        except Exception:
            return False

    def stands(self, ct, t, r):
        """Orthogonal neighbours of t I may stand on to act on t, those out of every enemy spike's reach first."""
        out = []
        for dx, dy in N4:
            s = (t[0] + dx, t[1] + dy)
            if not self.inb(s) or self.order_soon(s, r):
                continue
            here = s == self.here
            if not here and not self.walkable(ct, s):
                continue
            if self.bld.get(s) == (True, EntityType.MINE):
                continue        # never wait on my own mine: it is there to be stepped on
            hit = any(_cheb(s, e) <= 1 for e in self.en_sp)
            out.append((hit, s))
        out.sort()
        if out and not out[0][0]:
            out = [o for o in out if not o[0]]
        return [s for _h, s in out]

    def path_len(self, ct, goals, cap=BFS_CAP):
        """(steps, first step tile) of a shortest cardinal walk to one of goals, or None."""
        start = self.here
        if start in goals:
            return (0, start)
        prev = {start: None}
        q = [start]
        i = 0
        while i < len(q) and i < cap:
            c = q[i]
            i += 1
            for dx, dy in N4:
                n = (c[0] + dx, c[1] + dy)
                if n in prev or not self.walkable(ct, n):
                    continue
                prev[n] = c
                if n in goals:
                    k, m = 1, n
                    while prev[m] != start:
                        m = prev[m]
                        k += 1
                    return (k, m)
                q.append(n)
        return None

    def step_to(self, ct, n):
        if ct.get_move_cooldown() > 0:
            return False
        d = Position(self.here[0], self.here[1]).cardinal_direction_to(Position(n[0], n[1]))
        try:
            if ct.can_move(d) and mines.step_guard(ct, d):
                ct.move(d)
                return True
        except Exception:
            return False
        return False

    def go_act(self, ct, r, t, why):
        """Walk toward a stand of t; True when this turn went to it (a step or a wait beside t)."""
        st = self.stands(ct, t, r)
        if self.here in st:
            return "at"
        if not st:
            return None
        p = self.path_len(ct, set(st))
        if p is None:
            return None
        self.step_to(ct, p[1])
        return "moved"

    # ------------------------------------------------------------------ the turn
    def turn(self, ct):
        try:
            res = self.step(ct)
        except Exception:
            res = None
        if res and res.startswith("end"):
            dl(self.cfg, ct, "front.guard", "end", "%s sp=%d" % (res[4:], self.n_sp), None, self)
            try:
                ct.self_destruct()
            except Exception:
                pass

    def step(self, ct):
        r = ct.get_current_round()
        st = self.st
        if self.core is None:
            return "end nocore"
        pos = ct.get_position()
        self.here = (pos.x, pos.y)
        self.sense(ct)
        live = self.standing()
        zone = st["zone"]
        hitting = [e for e in self.en_sp
                   if any(_cheb(e, t) <= 1 for t in live) or any(_cheb(e, h) <= 1 for h in self.harv)]
        intr = [b for b in self.en_b if any(_cheb(b, t) <= zone for t in live) or self.core_d(b) <= zone]
        prev = self.prev if self.prev_r == r - 1 else set()
        self.prev, self.prev_r = set(self.en_b), r
        still = [b for b in intr if b in prev]      # it stopped (to dig, build or heal): a spike beside it strikes it
        if intr and self.seen is None:
            self.seen = r
            q = min(intr, key=lambda b: _cheb(b, self.here))
            dl(self.cfg, ct, "front.guard", "see", "foe=%d,%d" % q, q, self)
        if intr or hitting:
            self.busy = r
        if r > st["by"]:
            return "end time"
        if self.seen is None and r > st["wait_by"]:
            return "end none"
        if self.seen is not None and not intr and not hitting and r - self.busy > st["quiet"]:
            return "end quiet"
        # the end mark goes out one turn early (a unit's output of the turn it self-destructs is not kept in the
        # replay): the end of the next turn, unless an enemy builder / spike shows up in between (then later marks follow)
        nxt = "time" if r == st["by"] else "none" if (self.seen is None and r == st["wait_by"]) else \
            "quiet" if (self.seen is not None and not intr and not hitting and r - self.busy == st["quiet"]) else None
        if nxt:
            dl(self.cfg, ct, "front.guard", "end", "%s sp=%d next" % (nxt, self.n_sp), None, self)
        if hitting:
            e = min(hitting, key=lambda s: _cheb(s, self.here))
            if self.counter(ct, r, e, intr):
                return None
        if still:
            b = min(still, key=lambda q: min([_cheb(q, t) for t in live] or [9]))
            if self.intercept(ct, r, b, intr, live):
                return None
        auto = st["auto"] is not None
        if auto:
            # v145 front.auto: a walking intruder - my mine on its next tile when I stand beside that tile, else I walk
            # to stand by it (Chebyshev 2, out of enemy spike reach, on my pieces' side) so the spike goes in at once
            # when it stops; an enemy builder a few tiles further out is shadowed the same way
            near = [b for b in self.en_b if b not in still and
                    (any(_cheb(b, t) <= zone + 3 for t in live) or self.core_d(b) <= zone + 3)]
            if near:
                self.busy = r
                if self.walk_block(ct, r, near, prev, live):
                    return None
        if self.rebuild(ct, r):
            return None
        if self.walls(ct, r):
            return None
        if st["fill"] and self.fill(ct, r, live):
            return None
        if auto and self.enemy_walls(ct, r, live):
            return None
        self.idle(ct, r, live)
        return None

    # ------------------------------------------------------------------ v145 front.auto / front.fill
    def walk_block(self, ct, r, near, prev, live):
        b = min(near, key=lambda q: min([_cheb(q, t) for t in live] or [self.core_d(q)]))
        # its last step: a tile it stood on last turn, orthogonally beside it
        pb = [p for p in prev if abs(p[0] - b[0]) + abs(p[1] - b[1]) == 1]
        if pb and self.n_mines < self.st["mines"]:
            nxt = (2 * b[0] - pb[0][0], 2 * b[1] - pb[0][1])
            if abs(nxt[0] - self.here[0]) + abs(nxt[1] - self.here[1]) == 1 and self.free_spot(ct, nxt, r):
                P = Position(nxt[0], nxt[1])
                try:
                    if ct.can_act() and self.can_pay(ct, ct.get_mine_cost() + self.keep) and ct.can_build_mine(P):
                        ct.build_mine(P)
                        self.n_mines += 1
                        self.bld[nxt] = (True, EntityType.MINE)
                        dl(self.cfg, ct, "front.guard", "mine", "at=%d,%d foe=%d,%d ti=%d" % (
                            nxt[0], nxt[1], b[0], b[1], ct.get_global_resources()), nxt, self)
                        return True
                except Exception:
                    pass
        if _cheb(b, self.here) == 2 and not any(_cheb(self.here, e) <= 1 for e in self.en_sp):
            return True         # standing by it already: wait here
        goals = set()
        for dx in range(-2, 3):
            for dy in range(-2, 3):
                t = (b[0] + dx, b[1] + dy)
                if max(abs(dx), abs(dy)) != 2 or not self.walkable(ct, t) or self.order_soon(t, r):
                    continue
                if any(_cheb(t, e) <= 1 for e in self.en_sp) or self.bld.get(t) == (True, EntityType.MINE):
                    continue
                goals.add(t)
        if not goals:
            return False
        # the stands on my pieces' side first
        dmin = min(min([_cheb(t, q) for q in live] or [self.core_d(t)]) for t in goals)
        goals = set(t for t in goals if min([_cheb(t, q) for q in live] or [self.core_d(t)]) <= dmin + 1)
        p = self.path_len(ct, goals, 200)
        if p is None or p[0] > 8:
            return False
        if self.step_to(ct, p[1]):
            dl(self.cfg, ct, "front.guard", "shadow", "foe=%d,%d" % b, b, self)
        return True

    def fill_ok(self, ct, t, r):
        """t may take my barrier: empty plain ground in sight, not my core ring, not a tile the order uses, not an
        ore's outlet, and its passable orthogonal neighbours stay joined without it (a walk within 3 tiles)."""
        if self.core_d(t) <= 1 or t == self.here or not self.free_spot(ct, t, r) or self.order_steps(t, r):
            return False
        nb = []
        for dx, dy in N4:
            n = (t[0] + dx, t[1] + dy)
            if not self.inb(n):
                continue
            e = self.env.get(n)
            if e in ORE and self.bld.get(n) is None:
                return False    # a free ore beside it: its harvester's outlet may need t
            if n == self.here or self.walkable(ct, n):
                nb.append(n)
        if len(nb) <= 1:
            return True
        seen = {nb[0]}
        q = [nb[0]]
        i = 0
        while i < len(q):
            c = q[i]
            i += 1
            for dx, dy in N4:
                n = (c[0] + dx, c[1] + dy)
                if n in seen or n == t or _cheb(n, t) > 3:
                    continue
                if n != self.here and not self.walkable(ct, n):
                    continue
                seen.add(n)
                q.append(n)
        return all(n in seen for n in nb)

    def fill(self, ct, r, live):
        if len(self.done) >= self.st["fill"] + len(self.st["walls"]):
            return False
        cands = []
        for h in live:
            if self.front.get(h) != EntityType.HARVESTER:
                continue
            # it delivers: an orthogonal conveyor / splitter / core of mine beside it
            if not any(self.bld.get((h[0] + dx, h[1] + dy), (None, None))[0] is True and
                       self.bld[(h[0] + dx, h[1] + dy)][1] in LINE for dx, dy in N4):
                continue
            for dx, dy in N8:
                t = (h[0] + dx, h[1] + dy)
                if t in self.done or t in self.fill_bad:
                    continue
                cands.append((_cheb(t, self.here), t))
        cands.sort()
        for _d, t in cands[:6]:
            if not self.fill_ok(ct, t, r):
                continue
            res = self.go_act(ct, r, t, "fill")
            if res == "at":
                P = Position(t[0], t[1])
                if ct.can_act() and self.can_pay(ct, ct.get_barrier_cost() + self.keep) and ct.can_build_barrier(P):
                    ct.build_barrier(P)
                    self.done.add(t)
                    self.bld[t] = (True, EntityType.BARRIER)
                    dl(self.cfg, ct, "front.guard", "fill", "at=%d,%d ti=%d" % (t[0], t[1], ct.get_global_resources()),
                       t, self)
                return True
            if res == "moved":
                return True
            self.fill_bad.add(t)
        return False

    def enemy_walls(self, ct, r, live):
        """An enemy barrier on my core ring (Chebyshev 2 of my block), on an ore by my core side, or orthogonally
        beside a front piece of mine: attack it (2 Ti a hit)."""
        best = None
        for t, et in self.en_bld.items():
            if et != EntityType.BARRIER or self.core_d(t) > FRONT:
                continue
            on_ore = self.env.get(t) in ORE
            by_line = any(abs(t[0] - q[0]) + abs(t[1] - q[1]) == 1 for q in live)
            if not (self.core_d(t) <= 2 or on_ore or by_line):
                continue
            if any(_cheb(t, e) <= 1 for e in self.en_sp):
                continue
            k = (_cheb(t, self.here), t)
            if best is None or k < best:
                best = k
        if best is None:
            return False
        return self.hit_building(ct, r, best[1])

    # ------------------------------------------------------------------ actions
    def can_pay(self, ct, cost):
        return ct.get_global_resources() >= cost

    def build_spike_on(self, ct, r, cands, mark, detail):
        """cands: [(score tuple, tile)] sorted best first; build on the first reachable one, else walk to it."""
        for _sc, t in cands:
            res = self.go_act(ct, r, t, mark)
            if res == "at":
                P = Position(t[0], t[1])
                if ct.can_act() and self.can_pay(ct, ct.get_spike_cost() + (self.keep if mark != "counter" else 0)) and ct.can_build_spike(P):
                    ct.build_spike(P)
                    self.n_sp += 1
                    self.bld[t] = (True, EntityType.SPIKE)
                    dl(self.cfg, ct, "front.guard", mark, "at=%d,%d %s ti=%d n=%d" % (
                        t[0], t[1], detail, ct.get_global_resources(), self.n_sp), t, self)
                return True             # built, or waiting beside it (stock / cooldown)
            if res == "moved":
                return True
        return False

    def heal_hurt(self, ct, r, near):
        """Heal the most hurt spike of mine among `near` (tiles); True when the turn went to it."""
        hurt = sorted((hp - mx, t) for t, (hp, mx) in self.my_sp.items() if t in near and hp < mx)
        for _d, t in hurt:
            res = self.go_act(ct, r, t, "heal")
            if res == "at":
                P = Position(t[0], t[1])
                if ct.can_act() and ct.can_heal(P):
                    ct.heal(P)
                    dl(self.cfg, ct, "front.guard", "heal", "at=%d,%d" % t, t, self)
                return True
            if res == "moved":
                return True
        return False

    def counter(self, ct, r, e, intr):
        mine = [t for t in self.my_sp if _cheb(t, e) <= 1]
        if not mine:
            if self.n_sp >= self.st["cap"]:
                return False
            heal = [h for h in ((e[0] + dx, e[1] + dy) for dx, dy in N4) if self.walkable(ct, h) or h in self.en_b]
            cands = []
            for dx, dy in N8:
                t = (e[0] + dx, e[1] + dy)
                if not self.free_spot(ct, t, r):
                    continue
                nh = sum(1 for h in heal if _cheb(h, t) <= 1)
                nb = sum(1 for b in self.en_b if _cheb(b, t) <= 1)
                cands.append(((-nh - nb, _cheb(t, self.here)), t))
            cands.sort()
            return self.build_spike_on(ct, r, cands, "counter", "foe_sp=%d,%d" % e)
        if self.heal_hurt(ct, r, set(mine)):
            return True
        # my spike strikes it: help it down from a stand beside it while I can take a strike
        if ct.get_hp() > 12 and not any(_cheb(b, e) <= 1 for b in self.en_b):
            res = self.go_act(ct, r, e, "attack")
            if res == "at":
                P = Position(e[0], e[1])
                if ct.can_act() and self.can_pay(ct, 2) and ct.can_fire(P):
                    ct.fire(P)
                    dl(self.cfg, ct, "front.guard", "attack", "at=%d,%d spike" % e, e, self)
                return True
            return res == "moved"
        return False

    def intercept(self, ct, r, b, intr, live):
        reach = [t for t in self.my_sp if _cheb(t, b) <= 1]
        if reach:
            return self.heal_hurt(ct, r, set(reach))
        if self.n_sp >= self.st["cap"] or ct.get_global_resources() < ct.get_spike_cost():
            # no spike now: a hurt mine of mine beside it (it digs the mine out, 2 a hit against 5 HP) is healed, +4 a
            # round for 1 Ti - the digger cannot clear its way while I heal (DL front.guard heal ... mine)
            for t, (hp, mx) in sorted(self.my_mine.items(), key=lambda kv: kv[1][0]):
                if hp >= mx or abs(t[0] - b[0]) + abs(t[1] - b[1]) != 1:
                    continue
                res = self.go_act(ct, r, t, "heal")
                if res == "at":
                    P = Position(t[0], t[1])
                    if ct.can_act() and ct.can_heal(P):
                        ct.heal(P)
                        dl(self.cfg, ct, "front.guard", "heal", "at=%d,%d mine foe=%d,%d" % (t[0], t[1], b[0], b[1]), t,
                           self)
                    return True
                if res == "moved":
                    return True
            if self.n_sp >= self.st["cap"]:
                return False
        # tiles from which an enemy builder could build a spike that reaches a front piece
        danger = set()
        for t in live:
            for dx in range(-2, 3):
                for dy in range(-2, 3):
                    u = (t[0] + dx, t[1] + dy)
                    if self.inb(u) and (u in self.en_b or self.walkable(ct, u)):
                        danger.add(u)
        cands = []
        for dx, dy in N8:
            t = (b[0] + dx, b[1] + dy)
            if not self.free_spot(ct, t, r):
                continue
            n = sum(1 for ex, ey in N8 if (t[0] + ex, t[1] + ey) in danger)
            nb = sum(1 for q in intr if _cheb(q, t) <= 1)
            cands.append(((-nb, -n, _cheb(t, self.here)), t))
        cands.sort()
        return self.build_spike_on(ct, r, cands, "spike", "foe=%d,%d" % b)

    def rebuild(self, ct, r):
        for h in sorted(self.harv, key=lambda t: _cheb(t, self.here)):
            if self.bld.get(h) == (True, EntityType.HARVESTER):
                continue
            P = Position(h[0], h[1])
            try:
                if not ct.is_in_vision(P):
                    continue
                if ct.get_tile_building_id(P) is not None or ct.get_tile_builder_bot_id(P) is not None:
                    enemy = self.bld.get(h)
                    if enemy is not None and not enemy[0] and enemy[1] != EntityType.SPIKE:
                        if self.hit_building(ct, r, h):
                            return True
                    continue
            except Exception:
                continue
            if any(_cheb(e, h) <= 1 for e in self.en_sp):
                continue                # the spike first (counter)
            res = self.go_act(ct, r, h, "rebuild")
            if res == "at":
                if ct.can_act() and self.can_pay(ct, ct.get_harvester_cost()) and ct.can_build_harvester(P):
                    ct.build_harvester(P)
                    dl(self.cfg, ct, "front.guard", "rebuild", "harvester %d,%d ti=%d" % (
                        h[0], h[1], ct.get_global_resources()), h, self)
                    self.busy = r
                return True
            if res == "moved":
                return True
        for t, et in self.front.items():
            b = self.bld.get(t)
            if b is not None and not b[0] and b[1] != EntityType.SPIKE and t not in self.harv:
                if self.hit_building(ct, r, t):
                    return True
        return False

    def hit_building(self, ct, r, t):
        """Attack an enemy building on a tile of my line (2 Ti a hit)."""
        self.busy = r
        res = self.go_act(ct, r, t, "attack")
        if res == "at":
            P = Position(t[0], t[1])
            if ct.can_act() and self.can_pay(ct, 2) and ct.can_fire(P):
                ct.fire(P)
                dl(self.cfg, ct, "front.guard", "attack", "at=%d,%d wall" % t, t, self)
            return True
        return res == "moved"

    def walls(self, ct, r):
        for w in self.st["walls"]:
            if w in self.done:
                continue
            b = self.bld.get(w)
            if b is not None:
                if b == (True, EntityType.BARRIER):
                    self.done.add(w)
                continue
            if self.order_builds(w, r, "barrier") or any(rr >= r - LAG for rr in self.moves.get(w, ())):
                continue                # the order still stands there (its mines (8,11) r5 / (8,12) r7)
            res = self.go_act(ct, r, w, "wall")
            if res == "at":
                P = Position(w[0], w[1])
                if ct.can_act() and self.can_pay(ct, ct.get_barrier_cost()) and ct.can_build_barrier(P):
                    ct.build_barrier(P)
                    self.done.add(w)
                    self.bld[w] = (True, EntityType.BARRIER)
                    dl(self.cfg, ct, "front.guard", "wall", "at=%d,%d ti=%d" % (w[0], w[1], ct.get_global_resources()),
                       w, self)
                return True
            if res == "moved":
                return True
        return False

    def post_score(self, t, live):
        """How far t is from my farthest front piece (Chebyshev): the guard waits where it sees them all (vision r2 20)."""
        return max([_cheb(t, q) for q in live] or [0])

    def idle(self, ct, r, live):
        for w in self.st["walls"]:
            if w in self.done or w in self.bld:
                continue
            st = self.stands(ct, w, r)      # a wall the order still stands on: wait at its stand
            if st and self.here not in st:
                p = self.path_len(ct, set(st))
                if p is not None and not self.order_soon(p[1], r):
                    self.step_to(ct, p[1])
                    return
            break
        if live and r % 2 == 0:
            # the post: a tile of the core side from which the farthest front piece is nearest, not on the order's way,
            # not on my mine; walk there when it is at least one tile better than here
            cur = self.post_score(self.here, live)
            best = None
            for t, e in self.env.items():
                if self.core_d(t) > FRONT or t == self.here or not self.walkable(ct, t) or self.order_soon(t, r) \
                        or self.order_builds(t, r) or self.bld.get(t) == (True, EntityType.MINE):
                    continue
                k = (self.post_score(t, live), _cheb(t, self.here))
                if best is None or k < best[0]:
                    best = (k, t)
            if best is not None and best[0][0] < cur:
                p = self.path_len(ct, {best[1]})
                if p is not None and not self.order_soon(p[1], r):
                    self.step_to(ct, p[1])
                    return
        if not self.order_soon(self.here, r) and self.bld.get(self.here) != (True, EntityType.MINE):
            return
        best = None
        for dx, dy in N4:
            n = (self.here[0] + dx, self.here[1] + dy)
            if not self.walkable(ct, n) or self.order_soon(n, r) or self.bld.get(n) == (True, EntityType.MINE):
                continue
            k = (1 if (self.order_steps(n, r) or self.order_builds(n, r)) else 0, 0)
            if best is None or k < best[0]:
                best = (k, n)
        if best is not None:
            self.step_to(ct, best[1])
