"""Threat bot (never submit): siege_drain (experiments/2026-11-20-v5b-transfer/plan.md change 1, "위협 봇"). It drains the
titanium our salvo needs with the three shapes spike_raider lacks (measure.md:82-95), not copying a team:
  1. r40-110: 3-4 spikes within 2-4 tiles of the enemy core (not on its 4x4 block, R-SPK-02) and a builder that stays
     beside them healing (R-HEAL-01);
  2. r120-200: a sentinel and a gunner within 5 tiles of the enemy core, facing it (R-TUR-02 lines), fed by a Voltium
     harvester and ammo conversion (R-AMMO-01) - they draw core heals and gunner buys;
  3. two builders that heal its own core when it is hit, and an economy of its own (harvester + conveyor chains).
Roles by spawn order: 0-1 economy (titanium, then one Voltium chain), 2 spikes + healer, 3 turrets, 4-5 core healers.
Class attributes SPIKES / TURRETS switch shapes 1 / 2 off (siege_drain_clean.py, scene test (나)); TURRET_* and
VOLT_FIRST let variants change when and how many turrets come (core_rusher.py); the defaults are this bot."""
from collections import deque

from fcode import Direction, EntityType, Environment, Position

DIRS = (Direction.NORTH, Direction.EAST, Direction.SOUTH, Direction.WEST)
D4 = ((0, -1), (1, 0), (0, 1), (-1, 0))
D8 = ((0, -1, Direction.NORTH), (1, -1, Direction.NORTHEAST), (1, 0, Direction.EAST), (1, 1, Direction.SOUTHEAST),
      (0, 1, Direction.SOUTH), (-1, 1, Direction.SOUTHWEST), (-1, 0, Direction.WEST), (-1, -1, Direction.NORTHWEST))


def cheb_core(x, y, c):
    return max(max(c.x - x, 0, x - c.x - 1), max(c.y - y, 0, y - c.y - 1))


class Player:
    SPIKES = True
    TURRETS = True
    TURRET_ROLES = (3,)
    TURRET_FROM = 120
    TURRET_TO = 200
    TURRET_KINDS = (EntityType.SENTINEL, EntityType.GUNNER)
    VOLT_FIRST = False

    def __init__(self):
        self.home, self.n, self.plan, self.spikes, self.turrets = None, 0, None, [], []
        self.wall, self.empty, self.ores, self.vores, self.done = set(), set(), set(), set(), set()
        self.harv = 0

    def run(self, ct):
        try:
            et = ct.get_entity_type()
            me = ct.get_team()
            if et == EntityType.CORE:
                v = ct.get_global_voltium()
                if v > 0 and ct.can_convert_ammo(v):
                    ct.convert_ammo(v)
                t = next((t for t in ct.get_nearby_tiles(2) if ct.can_spawn(t)), None)
                if self.n < 6 and t is not None and ct.get_global_resources() >= ct.get_builder_bot_cost():
                    ct.spawn_builder(t)
                    self.n += 1
            elif et == EntityType.SPIKE:
                p = next((p for p in ct.get_attackable_tiles() if ct.can_fire(p)), None)
                if p is not None:
                    ct.fire(p)
            elif et == EntityType.SENTINEL:
                best = None
                for p in ct.get_attackable_tiles():
                    b = ct.get_tile_building_id(p)
                    if b is not None and ct.get_team(b) != me:
                        k = 0 if ct.get_entity_type(b) == EntityType.CORE else 1
                        if best is None or k < best[0]:
                            best = (k, p)
                if best is not None and ct.can_fire(best[1]):
                    ct.fire(best[1])
            elif et == EntityType.GUNNER:
                t = ct.get_gunner_target()
                if t is not None and ct.can_fire(t):
                    b = ct.get_tile_building_id(t) or ct.get_tile_builder_bot_id(t)
                    if b is not None and ct.get_team(b) != me:
                        ct.fire(t)
            elif et == EntityType.BUILDER_BOT:
                self.builder(ct, me)
        except Exception:
            pass

    def see(self, ct):
        for t in ct.get_nearby_tiles():
            k = (t.x, t.y)
            env = ct.get_tile_env(t)
            (self.wall.add if env in (Environment.WALL, Environment.VOID) or not ct.is_tile_passable(t) else self.wall.discard)(k)
            (self.empty.add if env == Environment.EMPTY and ct.is_tile_empty(t) else self.empty.discard)(k)
            free = ct.get_tile_building_id(t) is None
            (self.ores.add if env == Environment.ORE_TITANIUM and free else self.ores.discard)(k)
            (self.vores.add if env == Environment.ORE_VOLTIUM and free else self.vores.discard)(k)

    def step_to(self, ct, goals):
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
            return True
        return False

    def builder(self, ct, me):
        W, H = ct.get_map_width(), ct.get_map_height()
        if self.home is None:
            for b in ct.get_nearby_buildings():
                if ct.get_entity_type(b) == EntityType.CORE and ct.get_team(b) == me:
                    self.home = ct.get_position(b)
            self.role = ct.get_current_round() - 1      # spawned one a round, first run a round later (R-CORE-03)
            h = self.home
            self.guesses = [g for g in (Position(W - 2 - h.x, H - 2 - h.y), Position(W - 2 - h.x, h.y),
                                        Position(h.x, H - 2 - h.y)) if g != h]
        self.see(ct)
        for b in ct.get_nearby_buildings():
            if ct.get_entity_type(b) == EntityType.CORE and ct.get_team(b) != me:
                self.guesses = [ct.get_position(b)]
        r = ct.get_current_round()
        if self.role <= 1:
            self.economy(ct)
        elif self.role == 2 and self.SPIKES and r >= 40:
            self.siege(ct)
        elif self.role in self.TURRET_ROLES and self.TURRETS and r >= self.TURRET_FROM:
            self.guns(ct)
        elif self.role >= 4:
            self.heal_core(ct)
        elif self.role in (2, 3):
            self.economy(ct)

    def heal_core(self, ct):
        h = self.home
        ring = set((h.x + dx, h.y + dy) for dx in (-1, 0, 1, 2) for dy in (-1, 0, 1, 2)
                   if (dx in (-1, 2)) != (dy in (-1, 2)))
        if self.step_to(ct, ring):
            pos = ct.get_position()
            for dx, dy in D4:
                P = Position(pos.x + dx, pos.y + dy)
                if cheb_core(P.x, P.y, h) == 0 and ct.can_heal(P):
                    b = ct.get_tile_building_id(P)
                    if b is not None and ct.get_hp(b) < ct.get_max_hp(b):
                        ct.heal(P)
                    return

    def siege(self, ct):
        """3-4 spikes 2-4 tiles out from the enemy core, the side nearest my path first; then heal them."""
        e = self.guesses[0]
        pos = ct.get_position()
        for s in list(self.spikes):
            if ct.is_in_vision(s):
                b = ct.get_tile_building_id(s)
                if b is None or ct.get_team(b) != ct.get_team():
                    self.spikes.remove(s)
        if len(self.spikes) < 4 and ct.get_current_round() <= 110 and ct.get_global_resources() >= ct.get_spike_cost():
            cand = [g for g in self.empty if 2 <= cheb_core(g[0], g[1], e) <= 4 and all(
                max(abs(g[0] - s.x), abs(g[1] - s.y)) >= 2 for s in self.spikes)]
            if cand:
                g = min(cand, key=lambda g: (abs(g[0] - pos.x) + abs(g[1] - pos.y), g))
                self.beside(ct, g, lambda q: ct.can_build_spike(q) and (ct.build_spike(q), self.spikes.append(q)))
                return
            if cheb_core(pos.x, pos.y, e) > 4:
                self.step_to(ct, set((e.x + dx, e.y + dy) for dx in range(-3, 5) for dy in range(-3, 5)))
                return
        hurt = [s for s in self.spikes if ct.is_in_vision(s) and ct.get_tile_building_id(s) is not None
                and ct.get_hp(ct.get_tile_building_id(s)) < 40]
        s = (hurt or self.spikes[-1:] or [None])[0]
        if s is not None:
            self.beside(ct, (s.x, s.y), lambda q: ct.can_heal(q) and ct.heal(q))

    def guns(self, ct):
        """A sentinel 3-5 out and a gunner 2-3 out from the enemy core, each facing a core tile on its line."""
        e = self.guesses[0]
        if len(self.turrets) >= len(self.TURRET_KINDS) or ct.get_current_round() > self.TURRET_TO:
            return self.heal_core(ct)
        kind = self.TURRET_KINDS[len(self.turrets)]
        lo, hi, reach = (3, 5, (5, 4)) if kind == EntityType.SENTINEL else (2, 3, (3, 2))
        core = set((e.x + a, e.y + b) for a in (0, 1) for b in (0, 1))
        pos = ct.get_position()
        best = None
        for g in self.empty:
            if not lo <= cheb_core(g[0], g[1], e) <= hi:
                continue
            for dx, dy, dr in D8:
                n = reach[0] if dx == 0 or dy == 0 else reach[1]
                if any((g[0] + k * dx, g[1] + k * dy) in core for k in range(1, n + 1)):
                    d = abs(g[0] - pos.x) + abs(g[1] - pos.y)
                    if best is None or d < best[0]:
                        best = (d, g, dr)
                    break
        if best is None:
            self.step_to(ct, set((e.x + dx, e.y + dy) for dx in range(-4, 6) for dy in range(-4, 6)))
            return
        g, dr = best[1], best[2]
        cost = ct.get_sentinel_cost() if kind == EntityType.SENTINEL else ct.get_gunner_cost()
        if ct.get_global_resources() < cost:
            return

        def put(q):
            ok = ct.can_build_sentinel(q, dr) if kind == EntityType.SENTINEL else ct.can_build_gunner(q, dr)
            if ok:
                (ct.build_sentinel if kind == EntityType.SENTINEL else ct.build_gunner)(q, dr)
                self.turrets.append(q)
        self.beside(ct, g, put)

    def economy(self, ct):
        if self.plan is None:
            self.plan = self.chain_plan(ct)
        if self.plan is None:
            h = self.home
            pts = [(x, y) for x in range(1, ct.get_map_width(), 4) for y in range(1, ct.get_map_height(), 4)
                   if (x, y) not in self.empty and (x, y) not in self.wall and (x, y) not in self.ores]
            return pts and self.step_to(ct, {min(pts, key=lambda q: abs(q[0] - h.x) + abs(q[1] - h.y))})
        while self.plan:
            kind, (x, y), d = self.plan[0]
            b = ct.get_tile_building_id(Position(x, y)) if ct.is_in_vision(Position(x, y)) else None
            if b is not None:
                if ct.get_team(b) != ct.get_team():
                    self.plan = None
                    return
                self.plan.pop(0)
                self.harv += kind == "h"
                continue
            if ct.get_global_resources() < (ct.get_conveyor_cost() if kind == "c" else ct.get_harvester_cost()) + 30:
                return
            self.beside(ct, (x, y), (lambda q: ct.can_build_conveyor(q, d) and ct.build_conveyor(q, d)) if kind == "c"
                        else (lambda q: ct.can_build_harvester(q) and ct.build_harvester(q)))
            return
        self.plan = None

    def chain_plan(self, ct):
        """Nearest known ore (titanium; Voltium for builder 0 once it has two harvesters) with a walk of known empty
        tiles to a tile beside my core (<= 16): conveyors from the core end, then the harvester."""
        h = self.home
        core = set((h.x + a, h.y + b) for a in (0, 1) for b in (0, 1))
        pool = self.vores if (self.role == 0 and (self.harv >= 2 or self.VOLT_FIRST) and self.vores - self.done) else self.ores
        for o in sorted(pool - self.done, key=lambda o: abs(o[0] - h.x) + abs(o[1] - h.y))[:3]:
            self.done.add(o)
            starts = [(o[0] + dx, o[1] + dy) for dx, dy in D4]
            if any(s in core for s in starts):
                return [("h", o, None)]
            prev = {s: None for s in starts if s in self.empty}
            q = deque(prev)
            while q and len(prev) < 600:
                u = q.popleft()
                for k, (dx, dy) in enumerate(D4):
                    v = (u[0] + dx, u[1] + dy)
                    if v in core:
                        path = [u]
                        while prev[path[-1]] is not None:
                            path.append(prev[path[-1]])
                        jobs = [("c", u, DIRS[k])] + [("c", a, Position(a[0], a[1]).cardinal_direction_to(Position(b[0], b[1])))
                                                     for a, b in zip(path[1:], path[:-1])]
                        return jobs + [("h", o, None)] if len(jobs) <= 16 else None
                    if v in self.empty and v not in prev:
                        prev[v] = u
                        q.append(v)
        return None
