"""Threat bot (never submit): an early sentinel rush, the shape of Coreflood / WER (docs/strategy-v2.md 2-6, (ma)).
Builder 0 walks to the nearest Voltium ore it can see on the way to the map centre, builds a harvester and lays a
conveyor back along the path it walked, into its core. Builders 1 and 2 walk toward the enemy core (rotation guess,
then the core itself once seen) and build sentinels 4-5 tiles from it, facing a core tile on their line. The core
converts all Voltium every turn (once per turn, R-AMMO-01). Sentinels fire only at enemy entities (R-SEN-02, R-TUR-01)."""
from collections import deque

from fcode import Direction, EntityType, Environment, Position

DIRS = (Direction.NORTH, Direction.EAST, Direction.SOUTH, Direction.WEST)
D8 = ((0, -1, Direction.NORTH), (1, -1, Direction.NORTHEAST), (1, 0, Direction.EAST), (1, 1, Direction.SOUTHEAST),
      (0, 1, Direction.SOUTH), (-1, 1, Direction.SOUTHWEST), (-1, 0, Direction.WEST), (-1, -1, Direction.NORTHWEST))


def cheb(x, y, ex, ey):
    return max(max(ex - x, 0, x - ex - 1), max(ey - y, 0, y - ey - 1))


class Player:
    def __init__(self):
        self.role = None
        self.path = []
        self.ore = None
        self.stage = 0
        self.home = None
        self.enemy = None
        self.n = 0

    def run(self, ct):
        try:
            et = ct.get_entity_type()
            if et == EntityType.CORE:
                v = ct.get_global_voltium()
                if v > 0 and ct.can_convert_ammo(v):
                    ct.convert_ammo(v)
                if self.n < 3 and ct.get_global_resources() >= ct.get_builder_bot_cost():
                    for t in ct.get_nearby_tiles(2):
                        if ct.can_spawn(t):
                            ct.spawn_builder(t)
                            self.n += 1
                            break
            elif et == EntityType.BUILDER_BOT:
                self.builder(ct)
            elif et == EntityType.SENTINEL:
                me = ct.get_team()
                for p in ct.get_attackable_tiles():
                    try:
                        b = ct.get_tile_building_id(p)
                        if b is not None and ct.get_team(b) != me and ct.can_fire(p):
                            ct.fire(p)
                            return
                    except Exception:
                        pass
        except Exception:
            pass

    def step_to(self, ct, goal, avoid=None):
        """One step of a breadth-first path over the tiles seen so far (unseen tiles count as open)."""
        W, H = ct.get_map_width(), ct.get_map_height()
        if not hasattr(self, "wall"):
            self.wall = set()
        for t in ct.get_nearby_tiles():
            if ct.get_tile_env(t) in (Environment.WALL, Environment.VOID) or not ct.is_tile_passable(t):
                self.wall.add((t.x, t.y))
            else:
                self.wall.discard((t.x, t.y))
        pos = ct.get_position()
        start = (pos.x, pos.y)
        g = (goal.x, goal.y)
        prev = {start: None}
        q = deque([start])
        best = start
        while q:
            u = q.popleft()
            if abs(u[0] - g[0]) + abs(u[1] - g[1]) < abs(best[0] - g[0]) + abs(best[1] - g[1]):
                best = u
            if u == g:
                break
            for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
                v = (u[0] + dx, u[1] + dy)
                if 0 <= v[0] < W and 0 <= v[1] < H and v not in prev and (v not in self.wall or v == g):
                    prev[v] = u
                    q.append(v)
        u = best
        while prev.get(u) is not None and prev[u] != start:
            u = prev[u]
        if u == start:
            return False
        d = pos.cardinal_direction_to(Position(u[0], u[1]))
        if ct.can_move(d) and Position(u[0], u[1]) != avoid:
            ct.move(d)
            return True
        return False

    def builder(self, ct):
        pos = ct.get_position()
        W, H = ct.get_map_width(), ct.get_map_height()
        if self.home is None:
            for b in ct.get_nearby_buildings():
                if ct.get_entity_type(b) == EntityType.CORE and ct.get_team(b) == ct.get_team():
                    self.home = ct.get_position(b)
            self.role = ct.get_current_round() - 1        # builders are spawned one a round and first run a round later (R-CORE-03)
            hx, hy = self.home.x, self.home.y
            self.guesses = [Position(W - 2 - hx, H - 2 - hy), Position(W - 2 - hx, hy), Position(hx, H - 2 - hy)]
            self.guesses = [g for g in self.guesses if g != self.home]
            self.enemy = self.guesses[0]
            self.seen = False
        if self.role == 0:
            self.harvest(ct, pos, W, H)
        else:
            self.attack(ct, pos)

    def harvest(self, ct, pos, W, H):
        if self.stage == 0:              # walk out, remembering the path, until a Voltium ore is beside me
            if not self.path:
                hx, hy = self.home.x, self.home.y
                if not (hx <= pos.x <= hx + 1 or hy <= pos.y <= hy + 1):   # a diagonal spawn tile: step to a side
                    self.step_to(ct, Position(hx, pos.y) if abs(pos.x - hx) > 1 else Position(pos.x, hy))
                    return
                self.path = [pos]
            for d in DIRS:
                q = pos.add(d)
                if 0 <= q.x < W and 0 <= q.y < H and ct.get_tile_env(q) == Environment.ORE_VOLTIUM and ct.can_build_harvester(q):
                    ct.build_harvester(q)
                    self.stage = 1
                    return
            seen = [t for t in ct.get_nearby_tiles() if ct.get_tile_env(t) == Environment.ORE_VOLTIUM
                    and ct.get_tile_building_id(t) is None]
            goal = min(seen, key=lambda t: t.distance_squared(pos)) if seen else Position(W // 2, H // 2)
            if self.step_to(ct, goal, avoid=goal):
                p = ct.get_position()
                if p in self.path:
                    self.path = self.path[:self.path.index(p) + 1]
                else:
                    self.path.append(p)
            return
        # stage 1: back along the path, a conveyor on each tile pointing to the previous one, the first into the core
        k = len(self.path) - 1
        if k < 0:
            return
        tgt = self.path[k]
        prev = self.path[k - 1] if k > 0 else None
        if pos == tgt:
            if prev is not None:
                self.step_to(ct, prev)
            else:
                for d in DIRS:                    # stand on a side tile to build the last one
                    if ct.can_move(d):
                        ct.move(d)
                        return
            return
        if prev is None:
            dr = tgt.cardinal_direction_to(Position(min(max(tgt.x, self.home.x), self.home.x + 1),
                                                    min(max(tgt.y, self.home.y), self.home.y + 1)))
        else:
            dr = tgt.cardinal_direction_to(prev)
        if ct.can_build_conveyor(tgt, dr):
            ct.build_conveyor(tgt, dr)
            self.path.pop()

    def attack(self, ct, pos):
        me = ct.get_team()
        for b in ct.get_nearby_buildings():
            if ct.get_entity_type(b) == EntityType.CORE and ct.get_team(b) != me:
                self.enemy = ct.get_position(b)
                self.seen = True
        e = self.enemy
        if not self.seen and cheb(pos.x, pos.y, e.x, e.y) <= 2 and len(self.guesses) > 1:
            self.guesses.pop(0)                  # not there: the next symmetry
            self.enemy = self.guesses[0]
            return
        if cheb(pos.x, pos.y, e.x, e.y) > 6 or not self.seen:
            self.step_to(ct, e)
            return
        if ct.get_current_round() < 45 or ct.get_global_resources() < ct.get_sentinel_cost():
            return
        core = set((e.x + a, e.y + b) for a in (0, 1) for b in (0, 1))
        for d in DIRS:
            q = pos.add(d)
            if not (4 <= cheb(q.x, q.y, e.x, e.y) <= 5):
                continue
            for dx, dy, dr in D8:
                reach = 5 if dx == 0 or dy == 0 else 4
                if any((q.x + k * dx, q.y + k * dy) in core for k in range(1, reach + 1)) and ct.can_build_sentinel(q, dr):
                    ct.build_sentinel(q, dr)
                    return
        self.step_to(ct, e) if cheb(pos.x, pos.y, e.x, e.y) > 5 else self.step_to(ct, Position(pos.y % 2 + pos.x, pos.y))
