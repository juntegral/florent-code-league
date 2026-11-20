"""Threat bot (never submit), the top teams' spike pattern (docs/strategy-v4.md 1-1 L1/L4; WER, Merch in the v3 dissections).
Roles by spawn order: 0 approach mines, from r40 two corner spikes and five on the ring 4 out facing the enemy (the band a
salvo stands in), then economy; 1 economy (harvester + conveyor chain); 2-4 raiders: spikes beside enemy chains (Voltium
harvesters, then the ring 2 out from its core), healed, mines on the way. No launcher. R-SPK-01/02/03, R-HEAL-01."""
from collections import deque

from fcode import Direction, EntityType, Environment, Position

DIRS = (Direction.NORTH, Direction.EAST, Direction.SOUTH, Direction.WEST)
D4 = ((0, -1), (1, 0), (0, 1), (-1, 0))
CHAIN = (EntityType.CONVEYOR, EntityType.HARVESTER, EntityType.SPLITTER)


def cheb_core(x, y, c):
    return max(max(c.x - x, 0, x - c.x - 1), max(c.y - y, 0, y - c.y - 1))


class Player:
    def __init__(self):
        self.home, self.n, self.plan, self.mines, self.spikes = None, 0, None, 0, []
        self.wall, self.empty, self.ores, self.done = set(), set(), set(), set()

    def run(self, ct):
        try:
            et = ct.get_entity_type()
            if et == EntityType.CORE:
                t = next((t for t in ct.get_nearby_tiles(2) if ct.can_spawn(t)), None)
                if self.n < 5 and ct.get_global_resources() >= ct.get_builder_bot_cost() and t is not None:
                    ct.spawn_builder(t)
                    self.n += 1
            elif et == EntityType.SPIKE:
                p = next((p for p in ct.get_attackable_tiles() if ct.can_fire(p)), None)
                if p is not None:
                    ct.fire(p)            # no ammo; also clears mines (R-MIN-03); own units are never hit
            elif et == EntityType.BUILDER_BOT:
                self.builder(ct)
        except Exception:
            pass

    def see(self, ct):
        for t in ct.get_nearby_tiles():
            k = (t.x, t.y)
            env = ct.get_tile_env(t)
            (self.wall.add if env in (Environment.WALL, Environment.VOID) or not ct.is_tile_passable(t) else self.wall.discard)(k)
            (self.empty.add if env == Environment.EMPTY and ct.is_tile_empty(t) else self.empty.discard)(k)
            (self.ores.add if env == Environment.ORE_TITANIUM and ct.get_tile_building_id(t) is None else self.ores.discard)(k)

    def step_to(self, ct, goals):
        """One step toward the nearest of goals (set of (x, y)); True when standing on one."""
        pos = ct.get_position()
        s, W, H = (pos.x, pos.y), ct.get_map_width(), ct.get_map_height()
        if s in goals:
            return True
        prev, q, end = {s: None}, deque([s]), None
        while q and end is None:
            u = q.popleft()
            end = u if u in goals else None
            for v in ((u[0] + dx, u[1] + dy) for dx, dy in D4):
                if end is None and 0 <= v[0] < W and 0 <= v[1] < H and v not in prev and v not in self.wall:
                    prev[v] = u
                    q.append(v)
        while end is not None and prev[end] != s:
            end = prev[end]
        d = end and pos.cardinal_direction_to(Position(end[0], end[1]))
        if d and ct.can_move(d):
            ct.move(d)
        return False

    def beside(self, ct, tile, fn):          # walk next to tile (orthogonally), then fn(Position of tile)
        if self.step_to(ct, set((tile[0] + dx, tile[1] + dy) for dx, dy in D4)):
            fn(Position(tile[0], tile[1]))

    def put_spike(self, ct):
        return lambda q: ct.can_build_spike(q) and (ct.build_spike(q), self.spikes.append(q))

    def lay(self, ct, pos, ok):
        q = next((q for q in (Position(pos.x + dx, pos.y + dy) for dx, dy in D4) if ok(q) and ct.can_build_mine(q)), None)
        if q is not None:
            ct.build_mine(q)
            self.mines += 1
        return q is not None

    def builder(self, ct):
        me, W, H = ct.get_team(), ct.get_map_width(), ct.get_map_height()
        if self.home is None:
            for b in ct.get_nearby_buildings():
                if ct.get_entity_type(b) == EntityType.CORE and ct.get_team(b) == me:
                    self.home = ct.get_position(b)
            self.role = ct.get_current_round() - 1      # spawned one a round, first run a round later (R-CORE-03)
            h = self.home
            self.guesses = [g for g in (Position(W - 2 - h.x, H - 2 - h.y), Position(W - 2 - h.x, h.y),
                                        Position(h.x, H - 2 - h.y)) if g != h]
        self.see(ct)
        if not (self.role == 0 and self.home_work(ct)):
            self.economy(ct) if self.role <= 1 else self.raid(ct, me)

    def home_work(self, ct):
        h, e = self.home, self.guesses[0]
        ring = [(h.x + dx, h.y + dy) for dx in range(-4, 6) for dy in range(-4, 6)
                if cheb_core(h.x + dx, h.y + dy, h) == 4 and (dx + dy) % 3 == 0]
        corners = [(h.x - 1, h.y - 1), (h.x + 2, h.y - 1), (h.x - 1, h.y + 2), (h.x + 2, h.y + 2)]
        near = lambda c: abs(c[0] - e.x) + abs(c[1] - e.y)
        for c in sorted(corners, key=near)[:2] + sorted(ring, key=near)[:5]:
            if ct.get_current_round() >= 40 and c in self.empty and ct.get_global_resources() >= ct.get_spike_cost() + 20:
                self.beside(ct, c, lambda q: ct.can_build_spike(q) and ct.build_spike(q))
                return True
        if self.mines < 8 and ct.get_global_resources() >= 40:
            if not self.lay(ct, ct.get_position(), lambda q: 3 <= cheb_core(q.x, q.y, h) <= 4):
                self.step_to(ct, {(h.x + (4 if self.mines % 2 else -3), min(ct.get_map_height() - 1, max(0, h.y - 3 + self.mines)))})
            return True
        return False

    def economy(self, ct):
        if self.plan is None:
            self.plan = self.chain_plan(ct)
        if self.plan is None:           # no reachable ore known: walk to the nearest grid point not seen yet
            h = self.home
            pts = [(x, y) for x in range(1, ct.get_map_width(), 4) for y in range(1, ct.get_map_height(), 4)
                   if (x, y) not in self.empty and (x, y) not in self.wall and (x, y) not in self.ores]
            return pts and self.step_to(ct, {min(pts, key=lambda q: abs(q[0] - h.x) + abs(q[1] - h.y))})
        while self.plan:
            kind, (x, y), d = self.plan[0]
            b = ct.get_tile_building_id(Position(x, y)) if ct.is_in_vision(Position(x, y)) else None
            if b is not None and ct.get_team(b) == ct.get_team():
                self.plan.pop(0)
                continue
            if b is not None:
                self.plan = None
                return
            if ct.get_global_resources() < (ct.get_conveyor_cost() if kind == "c" else ct.get_harvester_cost()) + 30:
                return
            self.beside(ct, (x, y), (lambda q: ct.can_build_conveyor(q, d) and ct.build_conveyor(q, d)) if kind == "c"
                        else (lambda q: ct.can_build_harvester(q) and ct.build_harvester(q)))
            return
        self.plan = None

    def chain_plan(self, ct):
        """Nearest known Ti ore with a walk of known empty tiles beside my core (<= 14): conveyors core end first."""
        h = self.home
        core = set((h.x + a, h.y + b) for a in (0, 1) for b in (0, 1))   # path tiles: known empty ones
        for o in sorted(self.ores - self.done, key=lambda o: abs(o[0] - h.x) + abs(o[1] - h.y))[:3]:
            self.done.add(o)
            starts = [(o[0] + dx, o[1] + dy) for dx, dy in D4]
            if any(s in core for s in starts):
                return [("h", o, None)]
            prev = {s: None for s in starts if s in self.empty}
            q = deque(prev)
            while q and len(prev) < 500:
                u = q.popleft()
                for k, (dx, dy) in enumerate(D4):
                    v = (u[0] + dx, u[1] + dy)
                    if v in core:
                        path = [u]
                        while prev[path[-1]] is not None:
                            path.append(prev[path[-1]])
                        jobs = [("c", u, DIRS[k])] + [("c", a, Position(a[0], a[1]).cardinal_direction_to(Position(b[0], b[1])))
                                                     for a, b in zip(path[1:], path[:-1])]
                        return jobs + [("h", o, None)] if len(jobs) <= 14 else None
                    if v in self.empty and v not in prev:
                        prev[v] = u
                        q.append(v)
        return None

    def raid(self, ct, me):
        pos = ct.get_position()
        for s in self.spikes[-2:]:          # keep my last spikes alive
            if ct.is_in_vision(s):
                b = ct.get_tile_building_id(s)
                if b is None or ct.get_team(b) != me:
                    self.spikes.remove(s)
                elif ct.get_hp(b) <= 28 and pos.distance_squared(s) <= 8 and ct.get_global_resources() >= 2:
                    self.beside(ct, (s.x, s.y), lambda q: ct.can_heal(q) and ct.heal(q))
                    return
        enemy = {}
        for b in ct.get_nearby_buildings():
            if ct.get_team(b) != me:
                et = ct.get_entity_type(b)
                if et == EntityType.CORE:
                    self.guesses = [ct.get_position(b)]
                elif et in CHAIN:
                    p = ct.get_position(b)
                    volt = et == EntityType.HARVESTER and ct.get_tile_env(p) == Environment.ORE_VOLTIUM
                    enemy[(p.x, p.y)] = 5 if volt else (3 if cheb_core(p.x, p.y, self.guesses[0]) <= 2 else 1)
        e = self.guesses[0]
        if enemy and len(self.spikes) < 10 and ct.get_global_resources() >= ct.get_spike_cost():
            score = {}
            for (x, y), w in enemy.items():     # Voltium harvesters (ammo) first, then the entrance ring (Merch)
                for g in ((x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy):
                    if g in self.empty and cheb_core(g[0], g[1], e) >= 2:
                        score[g] = score.get(g, 0) + w
            if score:
                g = min(score, key=lambda k: (-score[k], abs(k[0] - pos.x) + abs(k[1] - pos.y)))
                self.beside(ct, g, self.put_spike(ct))
                return
        if max(abs(pos.x - e.x), abs(pos.y - e.y)) <= 3 and len(self.guesses) > 1 and not enemy:
            return self.guesses.pop(0)
        if self.mines < 6 and (pos.x + pos.y) % 5 == 0 and ct.get_global_resources() >= 60 and self.lay(ct, pos, lambda q: True):
            return
        self.step_to(ct, set((e.x + dx, e.y + dy) for dx in range(-3, 5) for dy in range(-3, 5)
                             if 2 <= cheb_core(e.x + dx, e.y + dy, e) <= 3))
