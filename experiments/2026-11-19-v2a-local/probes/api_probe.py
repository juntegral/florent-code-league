"""Rule probe (never submit). Checks on dev_open12:
(1) can the Core read get_hp / get_position of a far own builder, and what happens for a dead id;
(2) destroy + build_harvester in one builder turn, and whether the rebuilt harvester delivers at once;
(3) can_build_barrier on an empty ore tile. Lines start with AP on stderr."""
import sys
from fcode import Direction, EntityType, Environment, GameError, Position, Team


def say(ct, *a):
    print("AP", ct.get_current_round(), ct.get_team(), *a, file=sys.stderr)


class Player:
    def __init__(self):
        self.ids = []
        self.stage = 0
        self.ore = None
        self.last_col = None

    def run(self, ct):
        try:
            et = ct.get_entity_type()
            if et == EntityType.CORE:
                self.core(ct)
            elif et == EntityType.BUILDER_BOT:
                self.builder(ct)
        except GameError as e:
            say(ct, "GameError", e)
        except Exception as e:
            say(ct, "EXC", type(e).__name__, e)

    def core(self, ct):
        r = ct.get_current_round()
        if ct.get_team() != Team.A:
            return
        if len(self.ids) < 2:
            for t in ct.get_nearby_tiles(2):
                if ct.can_spawn(t):
                    self.ids.append(ct.spawn_builder(t))
                    break
        for i in self.ids:
            if r in (1, 15, 30, 31, 32, 40):
                for name in ("get_hp", "get_position", "get_entity_type"):
                    try:
                        say(ct, "core", name, i, getattr(ct, name)(i))
                    except Exception as e:
                        say(ct, "core", name, i, "raises", type(e).__name__, str(e)[:80])
        if r in (1, 15, 30, 31, 32, 40):
            say(ct, "unit_count", ct.get_unit_count())

    def builder(self, ct):
        r = ct.get_current_round()
        if ct.get_team() != Team.A:
            return
        pos = ct.get_position()
        me = ct.get_id()
        first = self.stage == 0 and r <= 2
        if self.stage == 0:
            # first builder: walk away (far from core) and self-destruct at round 30; second: harvest test
            self.stage = 1 if r == 0 else 2
        if self.stage == 1:
            if r < 25:
                d = Direction.EAST if r % 2 else Direction.SOUTH
                if ct.can_move(d):
                    ct.move(d)
            elif r == 30:
                say(ct, "self destruct at", pos)
                ct.self_destruct()
            return
        # stage 2: find an ore tile adjacent to a core-side tile
        if self.ore is None:
            best = None
            for t in ct.get_nearby_tiles():
                e = ct.get_tile_env(t)
                if e == Environment.ORE_TITANIUM:
                    if best is None or t.distance_squared(pos) < best.distance_squared(pos):
                        best = t
            self.ore = best
            say(ct, "ore", best)
            if best is None:
                return
        o = self.ore
        if pos.distance_squared(o) != 1:
            d = pos.cardinal_direction_to(o)
            for dd in (d, Direction.NORTH, Direction.EAST, Direction.SOUTH, Direction.WEST):
                if ct.can_move(dd) and pos.add(dd) != o:
                    ct.move(dd)
                    return
            return
        if r < 20:
            say(ct, "can_build_barrier on empty ore", ct.can_build_barrier(o), "can_fire", ct.can_fire(o))
            return
        ti = ct.get_global_resources()
        if ct.get_tile_building_id(o) is None:
            if ct.can_build_harvester(o):
                ct.build_harvester(o)
                say(ct, "built harvester; ti before", ti, "after", ct.get_global_resources(), "cost now", ct.get_harvester_cost())
        elif r < 60:
            c0 = ct.get_harvester_cost()
            ok = ct.can_destroy(o)
            ct.destroy(o)
            c1 = ct.get_harvester_cost()
            b = ct.can_build_harvester(o)
            if b:
                ct.build_harvester(o)
            say(ct, "pulse can_destroy", ok, "cost before/after destroy", c0, c1, "rebuilt", b, "ti", ti, "->", ct.get_global_resources(),
                "can_move after", ct.can_move(Direction.NORTH), "can_act", ct.can_act())
