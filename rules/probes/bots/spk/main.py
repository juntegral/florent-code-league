"""Probe bot (never submit) for R-SPK-02 and R-SPK-03, map dev_open12 (cores A (2,2), B (8,8)). Lines start with SK.
A: its builder tests can_build_spike on the free tiles of its OWN core's 4x4 block that it touches, walks to (5,4) and
   at round 25 builds a spike at (6,4); the spike strikes once (target (7,4)). Then the builder walks to (6,8) and tests
   can_build_spike on (7,8) (inside B's 4x4 block) and (6,7) (outside it, Chebyshev 2 from B's core).
B: its builder builds conveyors at (7,4) and (7,3), then stands on (7,4); it prints its own HP and both conveyors' HP."""
import sys
from fcode import Direction, EntityType, GameError, Position, Team


def say(ct, *a):
    print("SK", "r=%d" % ct.get_current_round(), "A" if ct.get_team() == Team.A else "B", *a, file=sys.stderr)


DIRS = (Direction.NORTH, Direction.EAST, Direction.SOUTH, Direction.WEST)


class Player:
    def __init__(self):
        self.spawned = False
        self.stage = 0
        self.ids = {}

    def goto(self, ct, goal):
        pos = ct.get_position()
        if pos == goal:
            return True
        # steps that bring me closer first (east/west before north/south when both do), then any other
        order = sorted(DIRS, key=lambda dd: (pos.add(dd).distance_squared(goal), dd.value))
        for dd in order:
            if ct.can_move(dd):
                ct.move(dd)
                break
        return False

    def run(self, ct):
        try:
            et = ct.get_entity_type()
            if et == EntityType.CORE:
                if not self.spawned:
                    for p in ct.get_nearby_tiles(2):
                        if ct.can_spawn(p):
                            ct.spawn_builder(p)
                            self.spawned = True
                            break
            elif et == EntityType.SPIKE:
                if self.stage == 0 and ct.can_fire(Position(7, 4)):
                    ct.fire(Position(7, 4))
                    self.stage = 1
                    say(ct, "spike fired at (7,4)")
            elif et == EntityType.BUILDER_BOT:
                if ct.get_team() == Team.A:
                    self.a(ct)
                else:
                    self.b(ct)
        except GameError as e:
            say(ct, "GameError", e)

    def a(self, ct):
        r = ct.get_current_round()
        pos = ct.get_position()
        if self.stage == 0:
            for d in DIRS:
                q = pos.add(d)
                if 1 <= q.x <= 4 and 1 <= q.y <= 4 and not (2 <= q.x <= 3 and 2 <= q.y <= 3) and ct.is_tile_empty(q):
                    say(ct, "own4x4 (%d,%d) can_build_spike=%s" % (q.x, q.y, ct.can_build_spike(q)))
            self.stage = 1
            return
        if self.stage == 1:
            if self.goto(ct, Position(5, 4)) and r >= 25:
                ok = ct.can_build_spike(Position(6, 4))
                ct.build_spike(Position(6, 4))
                say(ct, "built spike at (6,4) can=%s" % ok)
                self.stage = 2
            return
        if self.stage == 2 and r >= 32:
            if self.goto(ct, Position(6, 8)):
                say(ct, "enemy4x4 inside (7,8) can_build_spike=%s; outside cheb2 (6,7) can_build_spike=%s" % (
                    ct.can_build_spike(Position(7, 8)), ct.can_build_spike(Position(6, 7))))
                self.stage = 3

    def b(self, ct):
        r = ct.get_current_round()
        if self.stage == 0:
            if self.goto(ct, Position(8, 4)):
                if ct.can_build_conveyor(Position(7, 4), Direction.NORTH):
                    self.ids["c74"] = ct.build_conveyor(Position(7, 4), Direction.NORTH)
                    self.stage = 1
            return
        if self.stage == 1:
            if self.goto(ct, Position(8, 3)):
                if ct.can_build_conveyor(Position(7, 3), Direction.NORTH):
                    self.ids["c73"] = ct.build_conveyor(Position(7, 3), Direction.NORTH)
                    self.stage = 2
            return
        if self.stage == 2:
            if self.goto(ct, Position(8, 4)):
                self.stage = 3
            return
        if self.stage == 3:
            if self.goto(ct, Position(7, 4)):
                self.stage = 4
            return
        if 20 <= r <= 34:
            say(ct, "pos=%s bot_hp=%d conv(7,4)_hp=%d conv(7,3)_hp=%d" % (
                ct.get_position(), ct.get_hp(), ct.get_hp(self.ids["c74"]), ct.get_hp(self.ids["c73"])))
