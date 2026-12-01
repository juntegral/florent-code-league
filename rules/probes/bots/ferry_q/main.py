"""ferry_q (v52 build probe, 2026-11-29, docs/build-v52-2026-11-29.md): team A only.
r0 the core spawns one builder; r1 it lays a mine M on a free orthogonal neighbour; r2 it builds a launcher L on another
free neighbour (it then stands still); r3 the launcher (first run) reads M with get_tile_building_id / get_entity_type /
get_nearby_buildings, tries can_launch(builder -> M) and throws the builder to the passable tile in r2 26 of L farthest
east, then calls self_destruct() in the same turn. The core prints get_scale_percent every round.
Questions: (1) does a launcher see its own mine; (2) can a launcher self_destruct after a throw in the same turn, and does
the scale fall by the launcher's 10; (3) where is the thrown builder the next round."""
import sys

from fcode import EntityType, GameError, Position, Team

D4 = ((0, -1), (1, 0), (0, 1), (-1, 0))


def say(ct, role, *a):
    print("FQ", "r=%d" % ct.get_current_round(), role, *a, file=sys.stderr)


def tryit(f, *a):
    try:
        return "ok %s" % (f(*a),)
    except GameError as e:
        return "GameError(%s)" % e


class Player:
    def __init__(self):
        self.done = False

    def run(self, ct):
        if ct.get_team() != Team.A:
            return
        et = ct.get_entity_type()
        r = ct.get_current_round()
        if et == EntityType.CORE:
            if r <= 8:
                say(ct, "core", "scale=%.1f ti=%d" % (ct.get_scale_percent(), ct.get_global_resources()))
            if r == 0:
                p = ct.get_position()
                for dx in range(-2, 4):
                    for dy in range(-2, 4):
                        q = Position(p.x + dx, p.y + dy)
                        if 0 <= q.x < ct.get_map_width() and 0 <= q.y < ct.get_map_height() and ct.can_spawn(q):
                            say(ct, "core", "spawn at %s,%s -> %s" % (q.x, q.y, tryit(ct.spawn_builder, q)))
                            return
            if r == 30:
                ct.resign("probe done")
            return
        if et == EntityType.BUILDER_BOT:
            p = ct.get_position()
            if r <= 8:
                say(ct, "builder", "pos=%d,%d" % (p.x, p.y))
            if r == 1:
                for dx, dy in D4:
                    q = Position(p.x + dx, p.y + dy)
                    if ct.can_build_mine(q):
                        say(ct, "builder", "mine at %d,%d -> %s" % (q.x, q.y, tryit(ct.build_mine, q)))
                        return
            if r == 2:
                for dx, dy in D4:
                    q = Position(p.x + dx, p.y + dy)
                    if ct.can_build_launcher(q):
                        say(ct, "builder", "launcher at %d,%d -> %s" % (q.x, q.y, tryit(ct.build_launcher, q)))
                        return
            return
        if et == EntityType.LAUNCHER:
            if self.done:
                say(ct, "launcher", "alive again")
                return
            self.done = True
            p = ct.get_position()
            me = ct.get_team()
            bots = [u for u in ct.get_nearby_units(2) if ct.get_entity_type(u) == EntityType.BUILDER_BOT]
            say(ct, "launcher", "at %d,%d bots_adj=%d" % (p.x, p.y, len(bots)))
            for b in ct.get_nearby_buildings():
                q = ct.get_position(b)
                say(ct, "launcher", "nearby building %s mine_team=%s at %d,%d tile_building_id=%s" % (
                    ct.get_entity_type(b).value, ct.get_team(b) == me, q.x, q.y, ct.get_tile_building_id(q)))
            if not bots:
                return
            bp = ct.get_position(bots[0])
            for b in ct.get_nearby_buildings():
                if ct.get_entity_type(b) == EntityType.MINE:
                    q = ct.get_position(b)
                    say(ct, "launcher", "can_launch own builder -> own mine %d,%d = %s" % (q.x, q.y, ct.can_launch(bp, q)))
            best = None
            for q in ct.get_nearby_tiles(26):
                if ct.can_launch(bp, q):
                    k = (q.x - p.x) * 10 - abs(q.y - p.y)
                    if best is None or k > best[0]:
                        best = (k, q)
            say(ct, "launcher", "best %s" % (best[1],))
            say(ct, "launcher", "launch -> %s" % tryit(ct.launch, bp, best[1]))
            say(ct, "launcher", "can_act after=%s" % ct.can_act())
            say(ct, "launcher", "self_destruct -> %s" % tryit(ct.self_destruct))
