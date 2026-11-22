"""Probe bot (never submit) for two engine questions of docs/selection-argument-4.md 5.5 (P-A1, P-A2): can our units read
the ENEMY core's HP with get_hp, and in which round does a reader see the enemy's heal of its core. Run as both teams on
rules/probes/maps/dev_open12.map26 (12x12 open, cores A (2,2), B (8,8); core ids A 1, B 2, R-CORE-08). Lines start EC.
ECH_PART=read (P32): B never heals. ECH_PART=heal (P33): B's builder heals its core on fixed rounds.

Spawn order, which is the run order every round (doc:336, doc:870): A core, B core, A1, B1, A2, then A's two sentinels.
A1 therefore runs before B1 and A2 / the sentinels run after it.

A1 (spawned r0 on (4,4)): walks (4,4) -> (7,4) -> (7,8), the tile west of B's core tile (8,8). Every round it prints, for
  B's core id 2: get_hp / get_max_hp (or the GameError), is_in_vision and d2 of each footprint tile, whether id 2 is in
  get_nearby_buildings(), and once, from (4,4), get_tile_building_id((8,8)) outside vision. On r20..r24 it attacks (8,8)
  (builder attack, 2 dmg, R-ATK-03) and prints the HP right after; on r34 (heal part) once more. It also prints
  can_heal((8,8)) on the damaged enemy core.
A2 (spawned r1 on (1,4)): walks down x=1 to (1,10), builds sentinel S_far on (2,10) facing east (all of B's footprint is
  d2 >= 37 > 32 from it), walks to (4,11) (footprint tile (8,9) d2 20 in its vision, anchor (8,8) d2 25 not) and builds
  sentinel S_near on (4,10) facing east (footprint d2 16..29). Prints the same reading every round.
S_far, S_near (A sentinels): print the same reading every round (sentinel vision r2 32, doc:1705).
B1 (spawned r0 on (8,10), south of B's core tile (8,9), never moves): every round prints its own core's HP and
  can_heal((8,9)). Heal part: heals (8,9) on r26, r28, r30, r31, r34 when can_heal is True, printing HP before and after.
B core: prints its own HP every round (it runs first in the round).
A core resigns at r40 so the game ends early."""
import os
import sys

from fcode import Direction, EntityType, GameError, Position, Team

PART = os.environ.get("ECH_PART", "read")
ECORE = 2
FOOT = [(8, 8), (9, 8), (8, 9), (9, 9)]
A1_PATH = [(5, 4), (6, 4), (7, 4), (7, 5), (7, 6), (7, 7), (7, 8)]
A2_PATH = [(1, 5), (1, 6), (1, 7), (1, 8), (1, 9), (1, 10), "S_far", (1, 11), (2, 11), (3, 11), (4, 11), "S_near"]
ATTACK = (20, 21, 22, 23, 24) + ((34,) if PART == "heal" else ())
HEAL = (26, 28, 30, 31, 34) if PART == "heal" else ()


def say(ct, role, *a):
    print("EC", "r=%d" % ct.get_current_round(), "A" if ct.get_team() == Team.A else "B", role, *a, file=sys.stderr)


def hp_of(ct, i):
    try:
        return "%d/%d" % (ct.get_hp(i), ct.get_max_hp(i))
    except GameError as e:
        return "GameError(%s)" % e


def reading(ct, role):
    me = ct.get_position()
    vis = " ".join("(%d,%d):d2=%d:%s" % (x, y, me.distance_squared(Position(x, y)), "in" if ct.is_in_vision(Position(x, y))
                                         else "out") for x, y in FOOT)
    try:
        near = ECORE in ct.get_nearby_buildings()
    except GameError as e:
        near = "GameError(%s)" % e
    say(ct, role, "pos=(%d,%d) ecore_hp=%s nearby=%s vis %s" % (me.x, me.y, hp_of(ct, ECORE), near, vis))


class Player:
    def __init__(self):
        self.spawned = 0
        self.role = None
        self.k = 0
        self.probed_tile = False

    def run(self, ct):
        try:
            self.body(ct)
        except GameError as e:
            say(ct, self.role or "?", "uncaught GameError", e)

    def body(self, ct):
        et = ct.get_entity_type()
        team_a = ct.get_team() == Team.A
        r = ct.get_current_round()
        if et == EntityType.CORE:
            self.role = "core"
            if team_a and r >= 40:
                ct.resign("probe done")
                return
            if not team_a:
                say(ct, "core", "own_hp=%d/%d" % (ct.get_hp(), ct.get_max_hp()))
            want = [(4, 4), (1, 4)] if team_a else [(8, 10)]
            if self.spawned < len(want):
                p = Position(*want[self.spawned])
                if ct.can_spawn(p):
                    i = ct.spawn_builder(p)
                    say(ct, "core", "spawned id %d at (%d,%d)" % (i, p.x, p.y))
                    self.spawned += 1
            return
        if et == EntityType.SENTINEL:
            if self.role is None:
                self.role = "S_far" if ct.get_position().x == 2 else "S_near"
                say(ct, self.role, "first run id %d vision_r2 %d" % (ct.get_id(), ct.get_vision_radius_sq()))
            reading(ct, self.role)
            return
        if et != EntityType.BUILDER_BOT:
            return
        if self.role is None:
            p = ct.get_position()
            self.role = "B1" if not team_a else ("A1" if (p.x, p.y) == (4, 4) else "A2")
            say(ct, self.role, "first run id %d at (%d,%d)" % (ct.get_id(), p.x, p.y))
        getattr(self, self.role)(ct, r)

    def walk(self, ct, goal):
        me = ct.get_position()
        for d in (Direction.NORTH, Direction.EAST, Direction.SOUTH, Direction.WEST):
            q = me.add(d)
            if (q.x, q.y) == goal and ct.can_move(d):
                ct.move(d)
                return True
        return False

    def A1(self, ct, r):
        if not self.probed_tile:
            self.probed_tile = True
            try:
                v = ct.get_tile_building_id(Position(8, 8))
                say(ct, "A1", "get_tile_building_id((8,8)) out of vision -> %s" % v)
            except GameError as e:
                say(ct, "A1", "get_tile_building_id((8,8)) out of vision -> GameError(%s)" % e)
        reading(ct, "A1")
        if self.k < len(A1_PATH):
            if self.walk(ct, A1_PATH[self.k]):
                self.k += 1
            return
        t = Position(8, 8)
        if r in ATTACK:
            ok = ct.can_fire(t)
            ti = ct.get_global_resources()
            ct.fire(t)
            say(ct, "A1", "attack (8,8) can_fire=%s -> ecore_hp=%s Ti %d->%d" % (ok, hp_of(ct, ECORE), ti, ct.get_global_resources()))
        if r in (25, 27):
            say(ct, "A1", "can_heal((8,8)) on the damaged enemy core = %s" % ct.can_heal(t))

    def A2(self, ct, r):
        reading(ct, "A2")
        if self.k >= len(A2_PATH):
            return
        step = A2_PATH[self.k]
        if isinstance(step, tuple):
            if self.walk(ct, step):
                self.k += 1
            return
        p = Position(2, 10) if step == "S_far" else Position(4, 10)
        if ct.can_build_sentinel(p, Direction.EAST):
            i = ct.build_sentinel(p, Direction.EAST)
            say(ct, "A2", "built %s id %d at (%d,%d)" % (step, i, p.x, p.y))
            self.k += 1

    def B1(self, ct, r):
        t = Position(8, 9)
        core = ct.get_tile_building_id(t)
        can = ct.can_heal(t)
        say(ct, "B1", "own core id %s hp=%s can_heal((8,9))=%s" % (core, hp_of(ct, core), can))
        if r in HEAL:
            if can:
                before = ct.get_hp(core)
                ti = ct.get_global_resources()
                ct.heal(t)
                say(ct, "B1", "healed core hp %d->%d Ti %d->%d" % (before, ct.get_hp(core), ti, ct.get_global_resources()))
            else:
                try:
                    ct.heal(t)
                    say(ct, "B1", "heal with can_heal False accepted, hp=%s" % hp_of(ct, core))
                except GameError as e:
                    say(ct, "B1", "heal with can_heal False -> GameError(%s)" % e)
