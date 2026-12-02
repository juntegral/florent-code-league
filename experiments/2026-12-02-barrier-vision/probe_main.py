"""Probe: does an ENEMY barrier block what a builder senses behind it? A's builder waits on (4,2); B's builder walks to
(7,2), builds a barrier on (6,2) (between them), then stays on (7,2). A prints what it senses on (5..8,2) each round."""
from fcode import Direction, EntityType, Position

MOVES = {(1, 0): Direction.EAST, (-1, 0): Direction.WEST, (0, 1): Direction.SOUTH, (0, -1): Direction.NORTH}


class Player:
    def __init__(self, *a):
        pass

    def run(self, ct):
        r = ct.get_current_round()
        if r > 30:
            return
        et = ct.get_entity_type()
        tm = ct.get_team()
        if et == EntityType.CORE:
            if r == 1:
                p = ct.get_position()
                for q in (Position(p.x + 2, p.y), Position(p.x - 1, p.y), Position(p.x, p.y - 1), Position(p.x + 2, p.y + 1)):
                    if ct.can_spawn(q):
                        ct.spawn_builder(q)
                        return
            return
        p = ct.get_position()
        if str(tm).endswith("A"):
            res = []
            for x in (5, 6, 7, 8):
                q = Position(x, 2)
                try:
                    env = str(ct.get_tile_env(q)).split(".")[-1]
                except Exception as e:
                    env = "ERR"
                bid = None
                try:
                    bid = ct.get_tile_building_id(q)
                except Exception:
                    bid = "ERR"
                try:
                    uid = ct.get_tile_builder_bot_id(q)
                except Exception:
                    uid = "ERR"
                res.append("%d,2 env=%s bld=%s bot=%s" % (x, env, "-" if bid is None else ("ERR" if bid == "ERR" else str(ct.get_entity_type(bid)).split(".")[-1]), "-" if uid is None else ("ERR" if uid == "ERR" else "unit")))
            us = ["%d,%d" % (ct.get_position(u).x, ct.get_position(u).y) for u in ct.get_nearby_units() if ct.get_team(u) != tm]
            print("BP r%d A at %d,%d | %s | enemy units seen: %s" % (r, p.x, p.y, " ; ".join(res), us))
            return
        # B builder: walk to (7,2), then build barrier (6,2)
        goal = (7, 2)
        if (p.x, p.y) != goal:
            for (dx, dy), d in MOVES.items():
                if abs(p.x + dx - goal[0]) + abs(p.y + dy - goal[1]) < abs(p.x - goal[0]) + abs(p.y - goal[1]) and ct.can_move(d):
                    ct.move(d)
                    return
            return
        b = Position(6, 2)
        if ct.can_build_barrier(b):
            ct.build_barrier(b)
            print("BP r%d B built barrier 6,2" % r)
