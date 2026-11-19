"""Test opponent for gate (b), never submitted: it only lays mines (docs/florent-docs.md "Mine").
Three builders walk to ore tiles they see (nearest to the map centre first, then anything) and lay a hidden mine on every
empty tile beside them that is more than 3 tiles from their own core: the tiles a harvester builder stands on. Between
ores they walk to random points (seeded by unit id) and lay a mine on every second step. Up to 80 mines per builder. No harvesting."""
import random

from fcode import Direction, EntityType, Environment, Position

DIRS = (Direction.NORTH, Direction.EAST, Direction.SOUTH, Direction.WEST)


class Player:
    def __init__(self):
        self.rng = None
        self.goal = None
        self.n = 0
        self.home = None
        self.done = set()

    def run(self, ct):
        try:
            if self.rng is None:
                self.rng = random.Random(ct.get_id() * 31 + 7)
            et = ct.get_entity_type()
            if et == EntityType.CORE:
                if ct.get_unit_count() < 4 and ct.get_global_resources() >= ct.get_builder_bot_cost():
                    for t in ct.get_nearby_tiles(2):
                        if ct.can_spawn(t):
                            ct.spawn_builder(t)
                            break
            elif et == EntityType.BUILDER_BOT:
                self.builder(ct)
        except Exception:
            pass

    def far_from_home(self, p):
        return self.home is None or max(abs(p.x - self.home.x), abs(p.y - self.home.y)) > 3

    def builder(self, ct):
        pos = ct.get_position()
        W = ct.get_map_width()
        H = ct.get_map_height()
        if self.home is None:
            for b in ct.get_nearby_buildings():
                if ct.get_entity_type(b) == EntityType.CORE and ct.get_team(b) == ct.get_team():
                    self.home = ct.get_position(b)
        # lay a mine beside me when the tile is next to ore, or on every second round
        if self.n < 80 and ct.get_global_resources() >= ct.get_mine_cost():
            for d in DIRS:
                q = pos.add(d)
                if not (0 <= q.x < W and 0 <= q.y < H) or not self.far_from_home(q):
                    continue
                near_ore = False
                for d2 in DIRS:
                    o = q.add(d2)
                    if 0 <= o.x < W and 0 <= o.y < H and ct.is_in_vision(o) and \
                            ct.get_tile_env(o) in (Environment.ORE_TITANIUM, Environment.ORE_VOLTIUM):
                        near_ore = True
                if (near_ore or ct.get_current_round() % 2 == 0) and ct.can_build_mine(q):
                    ct.build_mine(q)
                    self.n += 1
                    return
        # pick a goal: an ore seen and not yet mined around, else a random point
        if self.goal is None or pos == self.goal or self.rng.random() < 0.03:
            ores = [t for t in ct.get_nearby_tiles() if ct.get_tile_env(t) in (Environment.ORE_TITANIUM,
                                                                               Environment.ORE_VOLTIUM)
                    and (t.x, t.y) not in self.done and self.far_from_home(t)]
            if ores:
                c = Position(W // 2, H // 2)
                self.goal = min(ores, key=lambda t: t.distance_squared(c))
                self.done.add((self.goal.x, self.goal.y))
            else:
                self.goal = Position(self.rng.randrange(W), self.rng.randrange(H))
        d = pos.cardinal_direction_to(self.goal)
        order = [d] + list(DIRS)
        for dd in order:
            if dd != Direction.CENTRE and ct.can_move(dd):
                ct.move(dd)
                return
