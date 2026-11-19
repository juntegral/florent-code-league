"""Threat bot (never submit): home spikes, mines on the approach and forward spikes on the enemy's chains, the shape of
WER / Merch (docs/strategy-v2.md 2-1, 2-2, (ma)). Builder 0 puts spikes on the four diagonal corners of its core and
mines on empty tiles 3-4 tiles out. Builders 1 and 2 walk toward the enemy core (rotation, then the mirrors), laying a
mine every 4th step past the middle, and build a spike beside every enemy conveyor or harvester they see (never on the
4x4 block around the enemy core, R-SPK-02). Spikes strike when an enemy bot or building is beside them (R-SPK-01)."""
from collections import deque

from fcode import Direction, EntityType, Environment, Position

DIRS = (Direction.NORTH, Direction.EAST, Direction.SOUTH, Direction.WEST)


class Player:
    def __init__(self):
        self.home = None
        self.n = 0
        self.mines = 0
        self.spikes = 0
        self.steps = 0
        self.wall = set()
        self.my_spikes = []       # forward spikes I built (for the variants)
        self.cut_targets = []     # enemy chain tiles those spikes were put next to

    def extra(self, ct, pos):
        """Hook for the variants (spike_mine_repair.py, spike_mine_block.py); the plain bot does nothing here."""
        return False

    def run(self, ct):
        try:
            et = ct.get_entity_type()
            if et == EntityType.CORE:
                if self.n < 3 and ct.get_global_resources() >= ct.get_builder_bot_cost():
                    for t in ct.get_nearby_tiles(2):
                        if ct.can_spawn(t):
                            ct.spawn_builder(t)
                            self.n += 1
                            break
            elif et == EntityType.SPIKE:
                me = ct.get_team()
                for p in ct.get_attackable_tiles():
                    for occ in (ct.get_tile_builder_bot_id(p), ct.get_tile_building_id(p)):
                        if occ is not None and ct.get_team(occ) != me and ct.can_fire(p):
                            ct.fire(p)
                            return
            elif et == EntityType.BUILDER_BOT:
                self.builder(ct)
        except Exception:
            pass

    def step_to(self, ct, goal):
        W, H = ct.get_map_width(), ct.get_map_height()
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
                if 0 <= v[0] < W and 0 <= v[1] < H and v not in prev and v not in self.wall:
                    prev[v] = u
                    q.append(v)
        u = best
        while prev.get(u) is not None and prev[u] != start:
            u = prev[u]
        if u != start:
            d = pos.cardinal_direction_to(Position(u[0], u[1]))
            if ct.can_move(d):
                ct.move(d)
                self.steps += 1

    def builder(self, ct):
        pos = ct.get_position()
        W, H = ct.get_map_width(), ct.get_map_height()
        me = ct.get_team()
        if self.home is None:
            for b in ct.get_nearby_buildings():
                if ct.get_entity_type(b) == EntityType.CORE and ct.get_team(b) == me:
                    self.home = ct.get_position(b)
            self.role = ct.get_current_round() - 1     # spawned one a round, first run a round later (R-CORE-03)
            hx, hy = self.home.x, self.home.y
            self.guesses = [g for g in (Position(W - 2 - hx, H - 2 - hy), Position(W - 2 - hx, hy),
                                        Position(hx, H - 2 - hy)) if g != self.home]
        hx, hy = self.home.x, self.home.y
        if self.role == 0:
            corners = [Position(hx - 1, hy - 1), Position(hx + 2, hy - 1), Position(hx - 1, hy + 2), Position(hx + 2, hy + 2)]
            for c in corners:
                if 0 <= c.x < W and 0 <= c.y < H and ct.is_in_vision(c) and ct.is_tile_empty(c) and ct.get_tile_env(c) != Environment.WALL:
                    if pos.distance_squared(c) == 1:
                        if ct.can_build_spike(c):
                            ct.build_spike(c)
                        return
                    self.step_to(ct, c)
                    return
            if self.mines < 12:
                for d in DIRS:
                    q = pos.add(d)
                    k = max(abs(q.x - hx - 0.5), abs(q.y - hy - 0.5))
                    if 3 <= k <= 4.5 and ct.can_build_mine(q):
                        ct.build_mine(q)
                        self.mines += 1
                        return
                ring = Position(hx + (4 if self.mines % 2 else -3), hy + (self.mines % 5) - 2)
                self.step_to(ct, Position(min(W - 1, max(0, ring.x)), min(H - 1, max(0, ring.y))))
            return
        # attackers
        if self.extra(ct, pos):
            return
        for b in ct.get_nearby_buildings():
            if ct.get_team(b) == me:
                continue
            et = ct.get_entity_type(b)
            if et == EntityType.CORE:
                self.guesses = [ct.get_position(b)]
            elif et in (EntityType.CONVEYOR, EntityType.HARVESTER) and self.spikes < 4:
                p = ct.get_position(b)
                for d in DIRS:
                    q = pos.add(d)
                    if abs(q.x - p.x) <= 1 and abs(q.y - p.y) <= 1 and ct.can_build_spike(q):
                        ct.build_spike(q)
                        self.spikes += 1
                        self.my_spikes.append(q)
                        self.cut_targets.append(p)
                        return
                self.step_to(ct, p)
                return
        e = self.guesses[0]
        if max(abs(pos.x - e.x), abs(pos.y - e.y)) <= 2 and len(self.guesses) > 1:
            self.guesses.pop(0)
            return
        half = abs(pos.x - hx) + abs(pos.y - hy) > abs(pos.x - e.x) + abs(pos.y - e.y)
        if half and self.mines < 10 and self.steps % 4 == 0:
            for d in DIRS:
                q = pos.add(d)
                if ct.can_build_mine(q):
                    ct.build_mine(q)
                    self.mines += 1
                    self.steps += 1
                    return
        self.step_to(ct, e)
