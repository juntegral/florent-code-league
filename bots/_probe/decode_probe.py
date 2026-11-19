"""Probe bot for the replay decoder (not a competition bot; never submit).

The core spawns one builder bot. The builder builds, one per round and on an orthogonally adjacent free tile, a fixed
list of buildings with fixed facings (conveyor EAST, splitter WEST, mine, barrier, gunner NORTHWEST, sentinel SOUTH,
launcher, spike), walking one step when nothing can be built. Then it destroys the first conveyor it built. Every action is
printed on stderr as `DP round id type x y dir` so the decoded replay can be compared with what the bot did.
Used by tools/replay/test_decode.py (field-meaning check, tools/replay/schema.md).
"""
import sys

from fcode import Direction, EntityType, GameError, Position

CARD = (Direction.NORTH, Direction.EAST, Direction.SOUTH, Direction.WEST)
PLAN = [("conveyor", Direction.EAST), ("splitter", Direction.WEST), ("mine", None), ("barrier", None),
        ("gunner", Direction.NORTHWEST), ("sentinel", Direction.SOUTH), ("launcher", None), ("spike", None)]


def say(ct, *a):
    print("DP", ct.get_current_round(), *a, file=sys.stderr)


class Player:
    def __init__(self):
        self.i = 0
        self.spawned = False
        self.first_conveyor = None
        self.destroyed = False
        self.step = 0
        self.walk_next = False

    def run(self, ct):
        try:
            et = ct.get_entity_type()
            if et == EntityType.CORE:
                if not self.spawned:
                    p = ct.get_position()
                    say(ct, ct.get_id(), "core", p.x, p.y)
                    for t in ct.get_nearby_tiles(2):
                        if ct.can_spawn(t):
                            ct.spawn_builder(t)
                            self.spawned = True
                            break
            elif et == EntityType.BUILDER_BOT:
                self.builder(ct)
        except GameError as e:
            say(ct, "GameError", e)

    def builder(self, ct):
        pos = ct.get_position()
        if self.walk_next:  # leave room: one step after every build
            self.walk_next = False
            self.walk(ct)
            return
        if self.i < len(PLAN):
            name, d = PLAN[self.i]
            et = getattr(EntityType, name.upper())
            for dd in CARD:
                q = pos.add(dd)
                try:
                    ok = ct.can_build(et, q, d) if d is not None else ct.can_build(et, q)
                except (GameError, TypeError):
                    ok = False
                if ok:
                    eid = ct.build(et, q, d) if d is not None else ct.build(et, q)
                    say(ct, eid, name, q.x, q.y, d.name if d is not None else "-")
                    if name == "conveyor":
                        self.first_conveyor = q
                    self.i += 1
                    self.walk_next = True
                    return
            self.walk(ct)
        elif not self.destroyed and self.first_conveyor is not None:
            if ct.can_destroy(self.first_conveyor):
                ct.destroy(self.first_conveyor)
                say(ct, "destroyed", self.first_conveyor.x, self.first_conveyor.y)
                self.destroyed = True
            else:
                self.walk(ct)

    def walk(self, ct):
        for k in range(4):
            d = CARD[(self.step + k) % 4]
            if ct.can_move(d):
                ct.move(d)
                self.step += 1
                return
