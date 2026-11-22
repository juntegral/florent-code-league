"""Probe bot (never submit) for the three engine questions of docs/selection-argument-6.md 5.5 (P-S6-1..3): P38 when a
newly built Spike first strikes an adjacent enemy, P39 a builder on an enemy conveyor tile (stand, build next to it,
build on it), P40 our cost scale after the ENEMY destroys our Spike. Run as both teams on
rules/probes/maps/dev_open12.map26 (12x12 open; core A footprint (2..3,2..3), core B footprint (8..9,8..9)).
SC_PART picks the part; lines start SC.

Builders walk by BFS over the 12x12 board (never through a core footprint; inside vision is_tile_passable decides).
A's core spawns A1 on (4,3); B's core spawns B1 on (7,8) (and B2 on (7,9) in part first).

SC_PART=first (P38): B1 walks to (6,6) and stays there, printing its HP every round. A1 walks to (5,4); once it sees
  B1 on (6,6) it builds spike S1 on (5,5) (B1 is on S1's diagonal). S1 prints, from its first run and every round,
  get_action_cooldown(), can_act() and can_fire((6,6)), and fires whenever can_fire((6,6)) is True and an enemy bot stands there, twice in all.
  A1 then walks to (4,8) and builds spike S2 on (5,8) with no enemy near. B2 waits on (5,11); once it sees S2 it
  waits 6 more rounds and then walks (5,10) -> (5,9) (next to S2) and stays. S2 prints the same, fires once when
  can_fire((5,9)) is True and B2 stands there. Every spike also prints the round of its first run.
SC_PART=conv (P39): B1 builds B conveyors on (6,4) and (6,5) (both facing NORTH) from (7,4) and (7,5), then waits on
  (10,2). A1 walks to (5,4) (west of (6,4)) and, once both conveyors stand, prints for the enemy conveyor (6,4) every
  can_build_* (conveyor, splitter, barrier, mine, spike, launcher, gunner, sentinel) and can_destroy, and calls
  build_spike((6,4)) and build_conveyor((6,4), NORTH), catching GameError. A1 then steps to (5,5) and prints
  is_tile_passable((6,5)) and can_move(EAST); moves EAST onto the enemy conveyor (6,5); prints its position, the
  builder and building on (6,5). Next round, standing there, it prints can_build_spike / can_build_barrier for its
  four neighbours and its own tile, and builds spike S on (7,5). S fires once at (6,4) when it can (its 8 tiles hold
  the enemy conveyor (6,4) with no bot and the enemy conveyor (6,5) with A1 on it) and prints the HP of A1 and both
  conveyors before and after; A1 prints them the round after.
SC_PART=scale (P40): A1 walks to (5,4), builds spike SA on (5,5), then spike SB on (6,4), then destroy()s SB itself
  (control). B1 walks to (6,5) (east of SA) and, from r15 with SB gone, attacks SA (2 a hit, R-ATK-02) until it is gone,
  then waits. A's spikes never fire in this part. Both cores print get_scale_percent() and get_spike_cost() every round
  (cores run first in a round, so a change in round r shows in r+1); A1 prints the scale right after each build and
  the destroy, and every round while it watches SA.
A's core resigns 3 rounds after its team's store flags are set (first: index 1 when S1 has struck twice, index 2 when
S2 has struck; conv: index 0 when S has struck; scale: index 0 when SA is gone), or at round END."""
import os
import sys
from collections import deque

from fcode import Direction, EntityType, GameError, Position, Team

PART = os.environ.get("SC_PART", "first")
W, H = 12, 12
CORES = {(x, y) for x in (2, 3, 8, 9) for y in (2, 3, 8, 9) if (x < 5) == (y < 5)}
CARD = (Direction.NORTH, Direction.EAST, Direction.SOUTH, Direction.WEST)
DXY = {Direction.NORTH: (0, -1), Direction.EAST: (1, 0), Direction.SOUTH: (0, 1), Direction.WEST: (-1, 0)}
END = 120
SPAWN = {"A": [(4, 3)], "B": [(7, 8), (7, 9)] if PART == "first" else [(7, 8)]}


def say(ct, role, *a):
    print("SC", "r=%d" % ct.get_current_round(), "A" if ct.get_team() == Team.A else "B", role, *a, file=sys.stderr)


def hp_of(ct, x, y):
    """'bld[type team hp] bot[team hp]' on (x,y), or 'novis'."""
    p = Position(x, y)
    if not ct.is_in_vision(p):
        return "(%d,%d)=novis" % (x, y)
    s = "(%d,%d)=" % (x, y)
    b = ct.get_tile_building_id(p)
    s += "bld[%s %s hp%d]" % (ct.get_entity_type(b).value, ct.get_team(b).name, ct.get_hp(b)) if b is not None else "bld[-]"
    u = ct.get_tile_builder_bot_id(p)
    s += " bot[%s hp%d]" % (ct.get_team(u).name, ct.get_hp(u)) if u is not None else " bot[-]"
    return s


def bld(ct, x, y):
    p = Position(x, y)
    if not ct.is_in_vision(p):
        return None
    b = ct.get_tile_building_id(p)
    return None if b is None else (ct.get_entity_type(b), ct.get_team(b).name)


def enemy_bot_on(ct, x, y):
    p = Position(x, y)
    if not ct.is_in_vision(p):
        return False
    u = ct.get_tile_builder_bot_id(p)
    return u is not None and ct.get_team(u) != ct.get_team()


def tryit(f, *a):
    try:
        v = f(*a)
        return "ok %s" % (v,)
    except GameError as e:
        return "GameError(%s)" % e


class Player:
    def __init__(self):
        self.role = None
        self.spawned = 0
        self.k = 0
        self.n = 0
        self.mark = None
        self.done_round = None

    def run(self, ct):
        try:
            self.body(ct)
        except Exception as e:  # never let a probe unit die silently
            say(ct, self.role or "?", "uncaught %s(%s)" % (type(e).__name__, e))

    def body(self, ct):
        et = ct.get_entity_type()
        team = "A" if ct.get_team() == Team.A else "B"
        r = ct.get_current_round()
        if et == EntityType.CORE:
            self.role = "core"
            self.core(ct, team, r)
        elif et == EntityType.BUILDER_BOT:
            if self.role is None:
                p = ct.get_position()
                self.role = {(4, 3): "A1", (7, 8): "B1", (7, 9): "B2"}.get((p.x, p.y), "builder")
                say(ct, self.role, "first run id %d at (%d,%d) hp=%d" % (ct.get_id(), p.x, p.y, ct.get_hp()))
            getattr(self, "%s_%s" % (PART, self.role))(ct, r)
        elif et == EntityType.SPIKE:
            p = ct.get_position()
            if self.role is None:
                self.role = "spike(%d,%d)" % (p.x, p.y)
                say(ct, self.role, "first run id %d cooldown=%d can_act=%s attackable %s" % (
                    ct.get_id(), ct.get_action_cooldown(), ct.can_act(),
                    sorted((q.x, q.y) for q in ct.get_attackable_tiles())))
            if team == "A" and PART in ("first", "conv"):
                self.spike(ct, p, r)

    # ------------------------------------------------------------ cores
    def core(self, ct, team, r):
        if team == "A":
            if r >= END or (self.done_round is not None and r >= self.done_round + 3):
                say(ct, "core", "resign at r%d" % r)
                ct.resign("probe done")
                return
            flags = (1, 2) if PART == "first" else (0,)
            if self.done_round is None and all(ct.read_store(i) == 1 for i in flags):
                self.done_round = r
        if PART == "scale":
            say(ct, "core", "scale=%r spike_cost=%d units=%d" % (ct.get_scale_percent(), ct.get_spike_cost(),
                                                                 ct.get_unit_count()))
        want = SPAWN[team]
        if self.spawned < len(want):
            p = Position(*want[self.spawned])
            if ct.can_spawn(p):
                i = ct.spawn_builder(p)
                self.spawned += 1
                say(ct, "core", "spawned id %d at (%d,%d) scale=%r" % (i, p.x, p.y, ct.get_scale_percent()))

    # ------------------------------------------------------------ walking
    def go(self, ct, goal):
        """One move along a shortest 4-way path to goal; True when standing on it (before or after the move)."""
        me = ct.get_position()
        s = (me.x, me.y)
        if s == goal:
            return True

        def free(x, y):
            if not (0 <= x < W and 0 <= y < H) or (x, y) in CORES:
                return False
            p = Position(x, y)
            return ct.is_tile_passable(p) if ct.is_in_vision(p) else True

        prev = {s: None}
        dq = deque([s])
        while dq:
            c = dq.popleft()
            if c == goal:
                break
            for d in CARD:
                n = (c[0] + DXY[d][0], c[1] + DXY[d][1])
                if n not in prev and free(*n):
                    prev[n] = c
                    dq.append(n)
        if goal not in prev:
            return False
        c = goal
        while prev[c] != s:
            c = prev[c]
        for d in CARD:
            if (s[0] + DXY[d][0], s[1] + DXY[d][1]) == c and ct.can_move(d):
                ct.move(d)
                me = ct.get_position()
                return (me.x, me.y) == goal
        return False

    # ------------------------------------------------------------ spikes (team A, parts first and conv)
    def spike(self, ct, p, r):
        key = (p.x, p.y)
        target, shots = {(5, 5): ((6, 6), 2), (5, 8): ((5, 9), 1), (7, 5): ((6, 4), 1)}[key]
        if self.n >= shots:
            if self.mark is None:
                self.mark = r
                say(ct, self.role, "next round %s" % " ".join(hp_of(ct, *t) for t in ((6, 4), (6, 5), (6, 6), (5, 9))))
            return
        t = Position(*target)
        cf = ct.can_fire(t)
        around = " ".join(hp_of(ct, *q) for q in ((6, 4), (6, 5), (6, 6))) if key == (7, 5) else hp_of(ct, *target)
        say(ct, self.role, "cooldown=%d can_act=%s can_fire(%d,%d)=%s enemy_bot_there=%s | %s" % (
            ct.get_action_cooldown(), ct.can_act(), target[0], target[1], cf, enemy_bot_on(ct, *target), around))
        if not cf or (key != (7, 5) and not enemy_bot_on(ct, *target)):   # S1, S2: only at an enemy bot
            return
        res = tryit(ct.fire, t)
        self.n += 1
        after = " ".join(hp_of(ct, *q) for q in ((6, 4), (6, 5), (6, 6))) if key == (7, 5) else hp_of(ct, *target)
        say(ct, self.role, "fire (%d,%d) -> %s strike %d; after %s cooldown=%d" % (
            target[0], target[1], res, self.n, after, ct.get_action_cooldown()))
        if key == (5, 5) and self.n == 2:
            ct.write_store(1, 1)
        if key == (5, 8):
            ct.write_store(2, 1)
        if key == (7, 5):
            ct.write_store(0, 1)

    # ------------------------------------------------------------ part first
    def first_A1(self, ct, r):
        if self.k == 0:
            if self.go(ct, (5, 4)) and enemy_bot_on(ct, 6, 6) and ct.can_build_spike(Position(5, 5)):
                say(ct, "A1", "before build: B1 on (6,6) %s" % hp_of(ct, 6, 6))
                i = ct.build_spike(Position(5, 5))
                say(ct, "A1", "built spike S1 id %d at (5,5) (B1 on its diagonal (6,6))" % i)
                self.k = 1
        elif self.k == 1:
            if self.go(ct, (4, 8)) and ct.can_build_spike(Position(5, 8)):
                i = ct.build_spike(Position(5, 8))
                say(ct, "A1", "built spike S2 id %d at (5,8) (no enemy near: %s)" % (i, hp_of(ct, 5, 9)))
                self.k = 2

    def first_B1(self, ct, r):
        here = self.go(ct, (6, 6))
        p = ct.get_position()
        say(ct, "B1", "pos=(%d,%d) hp=%d on_target=%s" % (p.x, p.y, ct.get_hp(), here))

    def first_B2(self, ct, r):
        if self.k == 0:
            if self.go(ct, (5, 11)) and bld(ct, 5, 8) == (EntityType.SPIKE, "A"):
                self.mark = r
                say(ct, "B2", "sees A spike on (5,8) at r%d; waits 6 rounds" % r)
                self.k = 1
        elif self.k == 1:
            if r >= self.mark + 6:
                self.k = 2
        if self.k == 2:
            here = self.go(ct, (5, 9))
            p = ct.get_position()
            say(ct, "B2", "pos=(%d,%d) hp=%d on_target=%s" % (p.x, p.y, ct.get_hp(), here))

    # ------------------------------------------------------------ part conv
    def conv_B1(self, ct, r):
        plan = [((7, 4), (6, 4)), ((7, 5), (6, 5))]
        if self.k < len(plan):
            stand, tgt = plan[self.k]
            if self.go(ct, stand) and ct.can_build_conveyor(Position(*tgt), Direction.NORTH):
                i = ct.build_conveyor(Position(*tgt), Direction.NORTH)
                say(ct, "B1", "built conveyor id %d at (%d,%d) facing north" % (i, tgt[0], tgt[1]))
                self.k += 1
            return
        self.go(ct, (10, 2))

    def conv_A1(self, ct, r):
        if self.k == 0:
            if self.go(ct, (5, 4)) and bld(ct, 6, 4) == (EntityType.CONVEYOR, "B") and bld(ct, 6, 5) == (EntityType.CONVEYOR, "B"):
                q = Position(6, 4)
                N, E = Direction.NORTH, Direction.EAST
                checks = [("conveyor", ct.can_build_conveyor(q, N)), ("splitter", ct.can_build_splitter(q, N)),
                          ("barrier", ct.can_build_barrier(q)), ("mine", ct.can_build_mine(q)),
                          ("spike", ct.can_build_spike(q)), ("launcher", ct.can_build_launcher(q)),
                          ("gunner", ct.can_build_gunner(q, E)), ("sentinel", ct.can_build_sentinel(q, E))]
                t0 = ct.get_global_resources()
                say(ct, "A1", "on enemy conveyor (6,4) from (5,4): %s can_destroy=%s | %s" % (
                    " ".join("can_build_%s=%s" % kv for kv in checks), ct.can_destroy(q), hp_of(ct, 6, 4)))
                s = tryit(ct.build_spike, q)
                c = tryit(ct.build_conveyor, q, N)
                say(ct, "A1", "build_spike((6,4)) -> %s; build_conveyor((6,4),N) -> %s; Ti %d->%d | %s" % (
                    s, c, t0, ct.get_global_resources(), hp_of(ct, 6, 4)))
                self.k = 1
            return
        if self.k == 1:
            if self.go(ct, (5, 5)):
                self.k = 2
            return
        if self.k == 2:
            q = Position(6, 5)
            say(ct, "A1", "at (5,5): is_tile_passable((6,5))=%s can_move(EAST)=%s | %s" % (
                ct.is_tile_passable(q), ct.can_move(Direction.EAST), hp_of(ct, 6, 5)))
            if ct.can_move(Direction.EAST):
                res = tryit(ct.move, Direction.EAST)
                p = ct.get_position()
                say(ct, "A1", "move(EAST) -> %s; pos=(%d,%d) | %s" % (res, p.x, p.y, hp_of(ct, 6, 5)))
                if (p.x, p.y) == (6, 5):
                    self.k = 3
            return
        if self.k == 3:
            p = ct.get_position()
            nb = [(p.x + dx, p.y + dy) for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0), (0, 0))]
            say(ct, "A1", "standing on (%d,%d) | %s | %s" % (p.x, p.y, hp_of(ct, p.x, p.y), " ".join(
                "(%d,%d):spike=%s,barrier=%s" % (x, y, ct.can_build_spike(Position(x, y)), ct.can_build_barrier(Position(x, y)))
                for x, y in nb)))
            if ct.can_build_spike(Position(7, 5)):
                s0 = ct.get_scale_percent()
                i = ct.build_spike(Position(7, 5))
                say(ct, "A1", "built spike S id %d at (7,5) while standing on the enemy conveyor (6,5): scale %r->%r" % (
                    i, s0, ct.get_scale_percent()))
                self.k = 4
            return
        if self.k == 4:
            p = ct.get_position()
            say(ct, "A1", "still at (%d,%d) hp=%d | %s %s" % (p.x, p.y, ct.get_hp(), hp_of(ct, 6, 4), hp_of(ct, 6, 5)))

    # ------------------------------------------------------------ part scale
    def scale_A1(self, ct, r):
        if not self.go(ct, (5, 4)):
            return
        steps = [("build", (5, 5)), ("build", (6, 4)), ("destroy", (6, 4))]
        if self.k < len(steps):
            kind, (x, y) = steps[self.k]
            q = Position(x, y)
            s0 = ct.get_scale_percent()
            if kind == "build" and ct.can_build_spike(q):
                i = ct.build_spike(q)
                say(ct, "A1", "built spike id %d at (%d,%d): scale %r->%r spike_cost=%d" % (
                    i, x, y, s0, ct.get_scale_percent(), ct.get_spike_cost()))
                self.k += 1
            elif kind == "destroy" and ct.can_destroy(q):
                ct.destroy(q)
                say(ct, "A1", "destroyed own spike (%d,%d): scale %r->%r spike_cost=%d" % (
                    x, y, s0, ct.get_scale_percent(), ct.get_spike_cost()))
                self.k += 1
            return
        sa = bld(ct, 5, 5)
        say(ct, "A1", "watch (5,5)=%s scale=%r spike_cost=%d" % (sa and sa[0].value, ct.get_scale_percent(), ct.get_spike_cost()))
        if sa is None and ct.read_store(0) != 1:
            ct.write_store(0, 1)

    def scale_B1(self, ct, r):
        if not self.go(ct, (6, 5)):
            return
        if self.k == 0:
            # start at r15: by then A1 has built SA and SB and destroyed SB (the log order shows it)
            if r < 15 or bld(ct, 5, 5) != (EntityType.SPIKE, "A") or bld(ct, 6, 4) is not None:
                return
            say(ct, "B1", "starts attacking SA (5,5); (6,4)=%s own_scale=%r" % (bld(ct, 6, 4), ct.get_scale_percent()))
            self.k = 1
        if self.k == 1:
            p = Position(5, 5)
            b = ct.get_tile_building_id(p)
            if b is None:
                say(ct, "B1", "target (5,5) gone; own scale=%r" % ct.get_scale_percent())
                self.k = 2
                return
            if ct.can_fire(p):
                h0 = ct.get_hp(b)
                t0 = ct.get_global_resources()
                ct.fire(p)
                try:
                    after = "%d" % ct.get_hp(b)
                except GameError as e:   # a destroyed building's id
                    after = "GameError(%s)" % e
                say(ct, "B1", "attack (5,5) spike hp %d->%s tile_building=%s Ti %d->%d own_scale=%r" % (
                    h0, after, ct.get_tile_building_id(p), t0, ct.get_global_resources(), ct.get_scale_percent()))
