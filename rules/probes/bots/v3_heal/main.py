"""Probe bot (never submit) for R-HEAL-01: a builder's heal costs 1 Ti and gives +4 HP to a friendly building on an
orthogonally adjacent tile. Team A: the builder builds a conveyor beside it, attacks it twice (own buildings take
builder attacks, R-ATK-01: 20 -> 16), then heals it once and prints HP and Ti before and after. Lines start HP."""
import sys
from fcode import Direction, EntityType, GameError, Team


def say(ct, *a):
    print("HP", "r=%d" % ct.get_current_round(), *a, file=sys.stderr)


class Player:
    def __init__(self):
        self.spawned = False
        self.t = None
        self.step = 0

    def run(self, ct):
        try:
            if ct.get_team() != Team.A:
                return
            if ct.get_entity_type() == EntityType.CORE:
                if not self.spawned:
                    for p in ct.get_nearby_tiles(2):
                        if ct.can_spawn(p):
                            ct.spawn_builder(p)
                            self.spawned = True
                            break
                return
            if ct.get_entity_type() != EntityType.BUILDER_BOT:
                return
            pos = ct.get_position()
            if self.t is None:
                for d in (Direction.NORTH, Direction.EAST, Direction.SOUTH, Direction.WEST):
                    q = pos.add(d)
                    if ct.can_build_conveyor(q, d):
                        ct.build_conveyor(q, d)
                        self.t = q
                        return
                return
            b = ct.get_tile_building_id(self.t)
            hp = ct.get_hp(b)
            if self.step < 2:
                if ct.can_fire(self.t):
                    ct.fire(self.t)
                    self.step += 1
                return
            if self.step == 2:
                ti = ct.get_global_resources()
                ok = ct.can_heal(self.t)
                ct.heal(self.t)
                say(ct, "heal can=%s hp_before=%d hp_after=%d ti_before=%d ti_after=%d" % (
                    ok, hp, ct.get_hp(b), ti, ct.get_global_resources()))
                self.step = 3
                return
            if self.step == 3:
                say(ct, "next round hp=%d" % hp)
                self.step = 4
        except GameError as e:
            say(ct, "GameError", e)
