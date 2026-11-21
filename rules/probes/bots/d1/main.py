"""Probe bot (never submit) for the three engine questions of decision 1 (docs/selection-argument-2.md 4.3 (나), section 13 /
review O11; docs/selection-argument-homecut.md 11 item 1): does a spike strike hit an enemy barrier, can the core spawn
when its ring is blocked, and what HP an enemy barrier has as the other team reads it. Map dev_open12 (12x12 open,
cores A (2,2), B (8,8)). Lines start with D1.

B, builder 1 ("site", first run r1): from (9,2) builds a barrier on (8,2), from (9,3) a barrier on (8,3), then waits on
  (10,6); it prints its two barriers' HP as its own team reads them.
B, builder 2 ("ring", first run r2): walks around A's core outside A's 4x4 block and, standing on an outside orthogonal
  neighbour, builds a barrier on each of the 12 ring tiles of A's core except (4,2), which gets a conveyor; prints
  "ring done" when all 12 hold its buildings, then waits on (6,6).
A, core: spawns one builder at r0; from r1 prints, whenever it changes, which ring tiles can_spawn is True on and what
  stands on each; once the ring is full (12 tiles hold a building) it tries spawn_builder on a barrier tile and on the
  conveyor tile, printing the outcome.
A, builder: walks to (6,2); every round from r10 to r40 prints get_hp / get_max_hp of B's barriers (8,2), (8,3) when
  in vision; at r>=20 builds a spike east on (7,2). The spike fires once at (8,2) when it can (its strike reaches the 8
  tiles around it, R-SPK-01, R-SPK-03). Afterwards the builder walks to (7,3) and attacks (8,3) (builder attack,
  doc:1016) three times, one a round, printing the barrier's HP the round after each."""
import sys
from collections import deque

from fcode import Direction, EntityType, GameError, Position, Team

DIRS = (Direction.NORTH, Direction.EAST, Direction.SOUTH, Direction.WEST)
DXY = {Direction.NORTH: (0, -1), Direction.EAST: (1, 0), Direction.SOUTH: (0, 1), Direction.WEST: (-1, 0)}
RING = [(x, y) for x in range(1, 5) for y in range(1, 5) if not (2 <= x <= 3 and 2 <= y <= 3)]
# ring tile -> the outside tile B's ring builder stands on to build it (orthogonal neighbour outside A's 4x4 block)
TOUR = [((5, 4), (4, 4)), ((5, 3), (4, 3)), ((5, 2), (4, 2)), ((5, 1), (4, 1)), ((3, 0), (3, 1)), ((2, 0), (2, 1)),
        ((0, 1), (1, 1)), ((0, 2), (1, 2)), ((0, 3), (1, 3)), ((0, 4), (1, 4)), ((2, 5), (2, 4)), ((3, 5), (3, 4))]
CONV_TILE = (4, 2)
BAR = [(8, 2), (8, 3)]


def say(ct, *a):
    print("D1", "r=%d" % ct.get_current_round(), "A" if ct.get_team() == Team.A else "B", *a, file=sys.stderr)


def what(ct, p):
    try:
        b = ct.get_tile_building_id(p)
    except GameError:
        return "?"
    if b is None:
        return "empty"
    return "%s/%s" % (ct.get_entity_type(b).name.lower(), "A" if ct.get_team(b) == Team.A else "B")


def step_to(ct, goal, avoid):
    """One move along a shortest 4-neighbour walk on the 12x12 open map, never through `avoid`."""
    pos = ct.get_position()
    s = (pos.x, pos.y)
    if s == goal:
        return True
    prev = {s: None}
    dq = deque([s])
    while dq:
        u = dq.popleft()
        if u == goal:
            break
        for d in DIRS:
            v = (u[0] + DXY[d][0], u[1] + DXY[d][1])
            if 0 <= v[0] < 12 and 0 <= v[1] < 12 and v not in prev and v not in avoid:
                prev[v] = u
                dq.append(v)
    if goal not in prev:
        return False
    v = goal
    while prev[v] != s:
        v = prev[v]
    for d in DIRS:
        if (s[0] + DXY[d][0], s[1] + DXY[d][1]) == v and ct.can_move(d):
            ct.move(d)
            break
    return False


A_BLOCK = set((x, y) for x in range(1, 5) for y in range(1, 5))
B_CORE = set((x, y) for x in (8, 9) for y in (8, 9))
A_CORE = set((x, y) for x in (2, 3) for y in (2, 3))


class Player:
    def __init__(self):
        self.spawned = 0
        self.role = None
        self.stage = 0
        self.k = 0
        self.last = None
        self.tried = False
        self.hits = 0

    def run(self, ct):
        try:
            et = ct.get_entity_type()
            if et == EntityType.CORE:
                self.core(ct)
            elif et == EntityType.SPIKE:
                if self.stage == 0 and ct.can_fire(Position(8, 2)):
                    ct.fire(Position(8, 2))
                    self.stage = 1
                    say(ct, "spike fired at (8,2)")
            elif et == EntityType.BUILDER_BOT:
                if self.role is None:
                    r = ct.get_current_round()
                    self.role = "A" if ct.get_team() == Team.A else ("site" if r <= 1 else "ring")
                if self.role == "A":
                    self.a(ct)
                elif self.role == "site":
                    self.site(ct)
                else:
                    self.ring(ct)
        except GameError as e:
            say(ct, "GameError", e)

    # ---- cores
    def core(self, ct):
        r = ct.get_current_round()
        want = 1 if ct.get_team() == Team.A else 2
        if self.spawned < want:
            order = [Position(4, 4)] if ct.get_team() == Team.A else []
            order += list(ct.get_nearby_tiles(2))
            for p in order:
                if ct.can_spawn(p):
                    ct.spawn_builder(p)
                    self.spawned += 1
                    break
            return
        if ct.get_team() != Team.A:
            return
        ok = [t for t in RING if ct.can_spawn(Position(*t))]
        cur = (tuple(ok), tuple(what(ct, Position(*t)) for t in RING))
        if cur != self.last:
            self.last = cur
            say(ct, "ring can_spawn n=%d %s | %s" % (len(ok), ok, " ".join("(%d,%d)=%s" % (t[0], t[1], w)
                                                                          for t, w in zip(RING, cur[1]))))
        full = all(w != "empty" for w in cur[1])
        if full and not self.tried:
            self.tried = True
            for t in ((1, 1), CONV_TILE):
                p = Position(*t)
                try:
                    i = ct.spawn_builder(p)
                    say(ct, "spawn_builder (%d,%d) holding %s -> spawned id %s" % (t[0], t[1], what(ct, p), i))
                except GameError as e:
                    say(ct, "spawn_builder (%d,%d) holding %s -> GameError %s" % (t[0], t[1], what(ct, p), e))

    # ---- team B
    def site(self, ct):
        r = ct.get_current_round()
        avoid = A_BLOCK | B_CORE | A_CORE | set(BAR)
        if self.stage == 0:
            if step_to(ct, (9, 2), avoid) and ct.can_build_barrier(Position(8, 2)):
                self.b82 = ct.build_barrier(Position(8, 2))
                say(ct, "built barrier (8,2)")
                self.stage = 1
            return
        if self.stage == 1:
            if step_to(ct, (9, 3), avoid) and ct.can_build_barrier(Position(8, 3)):
                self.b83 = ct.build_barrier(Position(8, 3))
                say(ct, "built barrier (8,3)")
                self.stage = 2
            return
        step_to(ct, (10, 6), avoid)
        if 10 <= r <= 45:
            say(ct, "own barriers hp (8,2)=%s (8,3)=%s" % (self._hp(ct, self.b82), self._hp(ct, self.b83)))

    def _hp(self, ct, b):
        try:
            return "%d/%d" % (ct.get_hp(b), ct.get_max_hp(b))
        except GameError:
            return "gone"

    def ring(self, ct):
        if self.k >= len(TOUR):
            step_to(ct, (6, 6), A_BLOCK | B_CORE)
            return
        stand, t = TOUR[self.k]
        if not step_to(ct, stand, A_BLOCK | B_CORE):
            return
        p = Position(*t)
        if what(ct, p) != "empty":
            say(ct, "ring tile (%d,%d) holds %s, skipped" % (t[0], t[1], what(ct, p)))
            self.k += 1
            return
        if t == CONV_TILE:
            if ct.can_build_conveyor(p, Direction.EAST):
                ct.build_conveyor(p, Direction.EAST)
                say(ct, "built conveyor on A's ring (%d,%d)" % t)
                self.k += 1
        elif ct.can_build_barrier(p):
            ct.build_barrier(p)
            say(ct, "built barrier on A's ring (%d,%d)" % t)
            self.k += 1
        if self.k >= len(TOUR):
            say(ct, "ring done")

    # ---- team A
    def a(self, ct):
        r = ct.get_current_round()
        avoid = B_CORE | A_CORE | set(BAR)
        if 10 <= r <= 45:
            out = []
            for t in BAR:
                p = Position(*t)
                try:
                    b = ct.get_tile_building_id(p)
                    out.append("(%d,%d)=%s" % (t[0], t[1], "none" if b is None else "%s %s %d/%d" % (
                        ct.get_entity_type(b).name.lower(), "A" if ct.get_team(b) == Team.A else "B", ct.get_hp(b),
                        ct.get_max_hp(b))))
                except GameError:
                    out.append("(%d,%d)=not-in-vision" % t)
            say(ct, "enemy barriers " + " ".join(out))
        if self.stage == 0:
            if step_to(ct, (6, 2), avoid) and r >= 20:
                p = Position(7, 2)
                if ct.can_build_spike(p):
                    ct.build_spike(p)
                    say(ct, "built spike (7,2)")
                    self.stage = 1
            return
        if self.stage == 1 and r >= 30:
            if step_to(ct, (7, 3), avoid | {(7, 2)}):
                self.stage = 2
            return
        if self.stage == 2 and self.hits < 3:
            p = Position(8, 3)
            if ct.can_fire(p):
                ct.fire(p)
                self.hits += 1
                say(ct, "attacked (8,3) hit %d" % self.hits)
