"""Rule-check script (not a competition bot; never submit): can builder bots alone destroy a core?

The core spawns RUSH_K bots (environment variable, default 4) on rounds 0..K-1 and nothing else.
Each bot remembers the tiles it has seen, finds the enemy core by map symmetry (rotation first,
then the two reflections), walks there by breadth-first search over remembered tiles (unknown
tiles count as passable) and hits the core every round. It prints `LAB ...` lines on stderr:
arrival, first hit, and its largest CPU time per turn (the BFS is the navigation the real bot
will need, so its cost is worth knowing). Used by experiments/2026-11-19-env/m6_rush.py.
"""
import os
import sys
from collections import deque

from fcode import Controller, Direction, EntityType, Environment, GameError, Position, Team

K = int(os.environ.get("RUSH_K", "4"))
CARD = (Direction.NORTH, Direction.EAST, Direction.SOUTH, Direction.WEST)
DELTA = {Direction.NORTH: (0, -1), Direction.EAST: (1, 0), Direction.SOUTH: (0, 1), Direction.WEST: (-1, 0)}
BLOCKING = (EntityType.HARVESTER, EntityType.BARRIER, EntityType.CORE, EntityType.GUNNER,
            EntityType.SENTINEL, EntityType.LAUNCHER, EntityType.SPIKE)


def log(ct, msg):
    t = "A" if ct.get_team() == Team.A else "B"
    print(f"LAB r={ct.get_current_round()} {t} {ct.get_entity_type().value} id={ct.get_id()} {msg}", file=sys.stderr)


class Player:
    def __init__(self):
        self.spawned = 0
        self.blocked = {}      # (x, y) -> True if a wall/void or a blocking building was seen there
        self.cands = None
        self.ci = 0
        self.enemy_core = None  # top-left tile of the enemy core once seen
        self.arrived = False
        self.max_us = 0
        self.hits = 0

    def run(self, ct: Controller) -> None:
        try:
            if ct.get_entity_type() == EntityType.CORE:
                self.core(ct)
            elif ct.get_entity_type() == EntityType.BUILDER_BOT:
                self.bot(ct)
        except GameError as e:
            log(ct, f"GameError {e}")

    def core(self, ct):
        p = ct.get_position()
        ct.write_store(0, p.x + 1)
        ct.write_store(1, p.y + 1)
        if ct.get_current_round() % 50 == 0:
            log(ct, f"hp={ct.get_hp()} Ti={ct.get_global_resources()}")
        if self.spawned < K:
            for t in ct.get_nearby_tiles(2):
                if ct.can_spawn(t):
                    ct.spawn_builder(t)
                    self.spawned += 1
                    break

    def bot(self, ct):
        w, h = ct.get_map_width(), ct.get_map_height()
        pos = ct.get_position()
        me = ct.get_team()
        if self.cands is None:
            cx, cy = ct.read_store(0) - 1, ct.read_store(1) - 1
            if cx < 0:
                return
            self.cands = [(w - 2 - cx, h - 2 - cy), (w - 2 - cx, cy), (cx, h - 2 - cy)]
        # remember what is in sight
        for t in ct.get_nearby_tiles():
            env = ct.get_tile_env(t)
            b = ct.get_tile_building_id(t)
            blk = env in (Environment.WALL, Environment.VOID)
            if b is not None:
                et = ct.get_entity_type(b)
                if et in BLOCKING:
                    blk = True
                if et == EntityType.CORE and ct.get_team(b) != me and self.enemy_core is None:
                    self.enemy_core = tuple(ct.get_position(b))
                    log(ct, f"sees enemy core at {self.enemy_core}")
            self.blocked[(t.x, t.y)] = blk
        if self.enemy_core is None:
            c = self.cands[self.ci]
            if ct.is_in_vision(Position(*c)):
                b = ct.get_tile_building_id(Position(*c))
                if b is None or ct.get_entity_type(b) != EntityType.CORE or ct.get_team(b) == me:
                    self.ci = (self.ci + 1) % len(self.cands)
                    c = self.cands[self.ci]
            ex, ey = c
        else:
            ex, ey = self.enemy_core
        core_tiles = [(ex, ey), (ex + 1, ey), (ex, ey + 1), (ex + 1, ey + 1)]
        # hit the core if a core tile is orthogonally adjacent
        for d in CARD:
            dx, dy = DELTA[d]
            q = (pos.x + dx, pos.y + dy)
            if q in core_tiles and self.enemy_core is not None:
                if not self.arrived:
                    self.arrived = True
                    log(ct, f"arrived next to enemy core at {tuple(pos)}")
                tp = Position(*q)
                if ct.can_fire(tp):
                    ct.fire(tp)
                    self.hits += 1
                self.note_cpu(ct)
                return
        # otherwise walk: BFS from here to any free tile orthogonally adjacent to the core
        goals = set()
        for (x, y) in core_tiles:
            for dx, dy in DELTA.values():
                q = (x + dx, y + dy)
                if q not in core_tiles and 0 <= q[0] < w and 0 <= q[1] < h and not self.blocked.get(q, False):
                    goals.add(q)
        step = self.bfs_step(ct, (pos.x, pos.y), goals, w, h)
        if step is not None and ct.can_move(step):
            ct.move(step)
        else:
            for d in CARD:  # blocked by a bot: sidestep
                if ct.can_move(d):
                    ct.move(d)
                    break
        self.note_cpu(ct)

    def bfs_step(self, ct, start, goals, w, h):
        if not goals:
            return None
        prev = {start: None}
        dq = deque([start])
        blocked = self.blocked
        found = None
        while dq:
            cur = dq.popleft()
            if cur in goals:
                found = cur
                break
            x, y = cur
            for d in CARD:
                dx, dy = DELTA[d]
                nx, ny = x + dx, y + dy
                q = (nx, ny)
                if q in prev or nx < 0 or ny < 0 or nx >= w or ny >= h or blocked.get(q, False):
                    continue
                if cur == start and ct.get_tile_builder_bot_id(Position(nx, ny)) is not None:
                    continue  # a bot stands there now
                prev[q] = (cur, d)
                dq.append(q)
        if found is None or found == start:
            return None
        cur = found
        while prev[cur][0] != start:
            cur = prev[cur][0]
        return prev[cur][1]

    def note_cpu(self, ct):
        us = ct.get_cpu_time_elapsed()
        if us > self.max_us:
            self.max_us = us
        r = ct.get_current_round()
        if r % 50 == 49:
            log(ct, f"max_cpu_us={self.max_us} hits={self.hits} hp={ct.get_hp()} known_tiles={len(self.blocked)}")
