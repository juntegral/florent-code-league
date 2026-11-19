"""CPU cost of the calls a real bot makes every turn (not a competition bot; never submit).
The core does nothing; the first builder bot of each team times, with ct.get_cpu_time_elapsed():
sensing every tile in vision, reading 16 store slots, and a breadth-first search over a full
W x H grid of plain Python tuples (the worst case for navigation on this map size).
One measurement kind per round so that no round goes over the limit. Prints `LAB ...` lines.
Used by experiments/2026-11-19-env/m12_api_cost.py.
"""
import sys
from collections import deque

from fcode import Controller, Direction, EntityType, Position, Team


def log(ct, msg):
    t = "A" if ct.get_team() == Team.A else "B"
    print(f"LAB r={ct.get_current_round()} {t} {msg}", file=sys.stderr)


class Player:
    def __init__(self):
        self.spawned = False

    def run(self, ct: Controller) -> None:
        try:
            self.turn(ct)
        except Exception as e:
            log(ct, f"error {type(e).__name__}: {e}")

    def turn(self, ct):
        r = ct.get_current_round()
        if ct.get_entity_type() == EntityType.CORE:
            if not self.spawned:
                for t in ct.get_nearby_tiles(2):
                    if ct.can_spawn(t):
                        ct.spawn_builder(t)
                        self.spawned = True
                        break
            return
        if ct.get_entity_type() != EntityType.BUILDER_BOT or r > 12:
            return
        w, h = ct.get_map_width(), ct.get_map_height()
        t0 = ct.get_cpu_time_elapsed()
        if r in (2, 3):
            tiles = ct.get_nearby_tiles()
            t1 = ct.get_cpu_time_elapsed()
            for t in tiles:
                ct.get_tile_env(t)
            t2 = ct.get_cpu_time_elapsed()
            for t in tiles:
                ct.get_tile_building_id(t)
            t3 = ct.get_cpu_time_elapsed()
            for t in tiles:
                ct.get_tile_builder_bot_id(t)
            t4 = ct.get_cpu_time_elapsed()
            ids = ct.get_nearby_buildings()
            for i in ids:
                ct.get_entity_type(i)
                ct.get_team(i)
                ct.get_position(i)
            t5 = ct.get_cpu_time_elapsed()
            log(ct, f"sense tiles={len(tiles)} get_nearby_tiles={t1 - t0}us env_all={t2 - t1}us building_id_all={t3 - t2}us "
                    f"bot_id_all={t4 - t3}us nearby_buildings({len(ids)})+3getters={t5 - t4}us")
        elif r in (4, 5):
            for i in range(16):
                ct.read_store(i)
            t1 = ct.get_cpu_time_elapsed()
            for d in (Direction.NORTH, Direction.EAST, Direction.SOUTH, Direction.WEST):
                ct.can_move(d)
            t2 = ct.get_cpu_time_elapsed()
            p = ct.get_position()
            for d in (Direction.NORTH, Direction.EAST, Direction.SOUTH, Direction.WEST):
                q = p.add(d)
                if 0 <= q.x < w and 0 <= q.y < h:
                    ct.can_build_conveyor(q, d)
                    ct.can_build_harvester(q)
            t3 = ct.get_cpu_time_elapsed()
            log(ct, f"read_store x16={t1 - t0}us can_move x4={t2 - t1}us can_build x8={t3 - t2}us")
        elif r in (6, 7, 8):
            # BFS over the whole grid, nothing blocked, from a corner (visits every tile)
            blocked = {}
            prev = {(0, 0): None}
            dq = deque([(0, 0)])
            while dq:
                x, y = dq.popleft()
                for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
                    nx, ny = x + dx, y + dy
                    q = (nx, ny)
                    if q in prev or nx < 0 or ny < 0 or nx >= w or ny >= h or blocked.get(q, False):
                        continue
                    prev[q] = (x, y)
                    dq.append(q)
            t1 = ct.get_cpu_time_elapsed()
            log(ct, f"bfs_dict full grid {w}x{h} visited={len(prev)} cost={t1 - t0}us")
        elif r in (9, 10, 11):
            # same search on flat lists indexed y*w+x (cheaper representation)
            n = w * h
            blocked = [False] * n
            prev = [-1] * n
            prev[0] = 0
            dq = [0]
            head = 0
            while head < len(dq):
                c = dq[head]
                head += 1
                x = c % w
                if x > 0 and prev[c - 1] < 0 and not blocked[c - 1]:
                    prev[c - 1] = c
                    dq.append(c - 1)
                if x < w - 1 and prev[c + 1] < 0 and not blocked[c + 1]:
                    prev[c + 1] = c
                    dq.append(c + 1)
                if c >= w and prev[c - w] < 0 and not blocked[c - w]:
                    prev[c - w] = c
                    dq.append(c - w)
                if c < n - w and prev[c + w] < 0 and not blocked[c + w]:
                    prev[c + w] = c
                    dq.append(c + w)
            t1 = ct.get_cpu_time_elapsed()
            log(ct, f"bfs_flat full grid {w}x{h} visited={len(dq)} cost={t1 - t0}us")
