"""Probe bot (never submit) for four engine questions: P34 Sentinel shot past a wall / conveyors, P35 Gunner line at a
wall / a building, P36 our cost scale after the ENEMY destroys our building, P37 Core vision measured from the 2x2
footprint or from the anchor. Run as both teams on rules/probes/maps/los16x12.map26 (16x12 mirror-x, cores A anchor
(1,1) footprint (1..2,1..2), B anchor (13,1); voltium ore (3,1), (3,2); walls (3,6), (3,10), (2,11), (3,11) and
mirrors; picture: rules/probes/src/mk_los16.py). LS_PART picks the part; lines start LS.

Builders walk by BFS over the known map (walls, cores) and, inside vision, is_tile_passable; each builder runs a task
list (build X at P from any orthogonal neighbour, attack P until no building is left, destroy P, stand on P).

LS_PART=sen (P34): A builds voltium harvesters (3,2), (3,1) (the core converts all voltium to ammo every round),
  sentinel S1 on (1,6) facing EAST (line (2..6,6); wall (3,6)), S2 on (1,8) facing EAST (line (2..6,8)), its own
  conveyor (2,8), and S3 on (1,11) facing EAST (line (2..6,11); walls (2,11), (3,11), the first next to S3). B's
  builder builds a barrier on (4,6) (behind the wall), a conveyor on (3,8), a barrier on (4,8) and a barrier on (4,11)
  (behind two walls). S1 fires at (4,6) and then (after its reload) at the wall tile (3,6), S2 once at (4,8), S3 once
  at (4,11), when the targets stand, no bot is on the line and ammo >= 10; each prints can_fire per line tile and
  the line (env, building type/team/hp) before and right after each shot, and the next round.
LS_PART=gun (P35): same harvesters; gunner G1 on (1,10) facing EAST (line (2..4,10); wall (3,10)) and G2 on (1,4)
  facing EAST (line (2..4,4)). B builds a barrier on (4,10) (behind the wall), a conveyor on (2,4) and a barrier on (3,4).
  Each gunner prints get_gunner_target and can_fire per line tile; G1 then calls fire((4,10)) and G2 fire((3,4))
  (caught GameError), and G2 then fires at its own target (2,4).
LS_PART=scale (P36): A has no ammo. A builds gunner GA on (7,5) facing NORTH (+20%), a barrier on (7,8) (+1%), a
  launcher on (7,10) (+10%), gunner GB on (5,7) facing NORTH, then destroys GB itself (control: own destroy). B builds a
  voltium harvester on (12,2) and a sentinel on (10,10) facing WEST, which shoots the launcher (7,10) until it is gone;
  B's builder attacks (7,5) until it is gone, then (7,8). A core and B core print get_scale_percent() and the gunner /
  barrier cost every round (cores run first in a round); A's builder prints the scale right after each of its own
  builds and its destroy, and then watches the three tiles.
LS_PART=vision (P37): A spawns nothing. A core prints every round: its vision r2, len(get_nearby_tiles()), and for each
  test tile is_in_vision and membership in get_nearby_tiles(); then every entity in get_nearby_entities() (type, team,
  position) and, for the enemy builder's id once seen, get_hp / get_position (or the GameError). On r0 it also calls
  get_nearby_entities and get_nearby_tiles with dist_sq 36, 37 and 400. B's builder walks
  (9,2) -> (8,2) -> (7,2) -> (5,2) -> (8,2) -> (9,2) -> (6,5), 4 rounds on each, printing its position.
  Test tiles, d2 from the nearest footprint tile / from the anchor (1,1) / from the centre (1.5,1.5):
  (5,2) 9/17/12.5, (7,2) 25/37/30.5, (8,2) 36/50/42.5, (9,2) 49/65/56.5, (6,5) 25/41/32.5, (1,8) 36/49/42.5,
  (0,8) 37/50/44.5 -- vision r2 36.
The A core resigns 3 rounds after its team's store flags are set (scale: index 0 by A's builder; sen: indexes 1, 2,
3 and gun: 1, 2, one per turret), or at round END."""
import os
import sys
from collections import deque

from fcode import Direction, EntityType, GameError, Position, Team

PART = os.environ.get("LS_PART", "sen")
W, H = 16, 12
WALLS = {(3, 6), (3, 10), (2, 11), (3, 11), (12, 6), (12, 10), (13, 11), (12, 11)}
CORES = {(x, y) for x in (1, 2, 13, 14) for y in (1, 2)}
CARD = (Direction.NORTH, Direction.EAST, Direction.SOUTH, Direction.WEST)
END = {"sen": 150, "gun": 150, "scale": 150, "vision": 70}[PART]

TASKS = {
    "sen": {
        "A": [("harvester", (3, 2), None), ("harvester", (3, 1), None), ("sentinel", (1, 6), Direction.EAST),
              ("sentinel", (1, 8), Direction.EAST), ("conveyor", (2, 8), Direction.NORTH),
              ("sentinel", (1, 11), Direction.EAST), ("stand", (6, 1), 0)],
        "B": [("barrier", (4, 6), None), ("conveyor", (3, 8), Direction.NORTH), ("barrier", (4, 8), None),
              ("barrier", (4, 11), None), ("stand", (9, 4), 0)],
    },
    "gun": {
        "A": [("harvester", (3, 2), None), ("harvester", (3, 1), None), ("gunner", (1, 10), Direction.EAST),
              ("gunner", (1, 4), Direction.EAST), ("stand", (6, 1), 0)],
        "B": [("barrier", (4, 10), None), ("conveyor", (2, 4), Direction.NORTH), ("barrier", (3, 4), None),
              ("stand", (9, 6), 0)],
    },
    "scale": {
        "A": [("gunner", (7, 5), Direction.NORTH), ("barrier", (7, 8), None), ("launcher", (7, 10), None),
              ("gunner", (5, 7), Direction.NORTH), ("destroy", (5, 7), None), ("stand", (5, 6), 0), ("watch", None, None)],
        "B": [("harvester", (12, 2), None), ("sentinel", (10, 10), Direction.WEST), ("attack", (7, 5), None),
              ("attack", (7, 8), None), ("stand", (10, 7), 0)],
    },
    "vision": {
        "A": [],
        "B": [("stand", (9, 2), 3), ("stand", (8, 2), 3), ("stand", (7, 2), 3), ("stand", (5, 2), 3),
              ("stand", (8, 2), 3), ("stand", (9, 2), 3), ("stand", (6, 5), 3), ("stand", (6, 5), 99)],
    },
}
FLAG = {6: 1, 8: 2, 11: 3, 10: 1, 4: 2}   # store index each A turret sets when done, by its row
VIS_TILES = [(5, 2), (7, 2), (8, 2), (9, 2), (6, 5), (1, 8), (0, 8)]


def say(ct, role, *a):
    print("LS", "r=%d" % ct.get_current_round(), "A" if ct.get_team() == Team.A else "B", role, *a, file=sys.stderr)


def tile(ct, x, y):
    """env, building (type team hp) and bot on (x,y), or 'novis'."""
    p = Position(x, y)
    if not ct.is_in_vision(p):
        return "(%d,%d)=novis" % (x, y)
    s = "(%d,%d)=%s" % (x, y, ct.get_tile_env(p).value)
    b = ct.get_tile_building_id(p)
    if b is not None:
        s += " bld[%s %s hp%d]" % (ct.get_entity_type(b).value, ct.get_team(b).name, ct.get_hp(b))
    u = ct.get_tile_builder_bot_id(p)
    if u is not None:
        s += " bot[%s hp%d]" % (ct.get_team(u).name, ct.get_hp(u))
    return s


def line(ct, tiles):
    return " | ".join(tile(ct, x, y) for x, y in tiles)


def bld(ct, x, y):
    """(type, team name) of the building on (x,y), or None."""
    p = Position(x, y)
    if not ct.is_in_vision(p):
        return None
    b = ct.get_tile_building_id(p)
    return None if b is None else (ct.get_entity_type(b), ct.get_team(b).name)


def try_fire(ct, x, y):
    a0 = ct.get_global_ammo()
    try:
        ct.fire(Position(x, y))
        return "ok ammo %d->%d" % (a0, ct.get_global_ammo())
    except GameError as e:
        return "GameError(%s) ammo %d->%d" % (e, a0, ct.get_global_ammo())


class Player:
    def __init__(self):
        self.role = None
        self.spawned = 0
        self.k = 0
        self.stay = 0
        self.done = False
        self.done_round = None
        self.enemy_ids = []

    def run(self, ct):
        try:
            self.body(ct)
        except Exception as e:  # never let a probe unit die silently
            say(ct, self.role or "?", "uncaught %s(%s)" % (type(e).__name__, e))

    def body(self, ct):
        et = ct.get_entity_type()
        team = "A" if ct.get_team() == Team.A else "B"
        r = ct.get_current_round()
        if et == EntityType.CORE:
            self.role = "core"
            self.core(ct, team, r)
        elif et == EntityType.BUILDER_BOT:
            if self.role is None:
                self.role = "builder"
                p = ct.get_position()
                say(ct, "builder", "first run id %d at (%d,%d)" % (ct.get_id(), p.x, p.y))
            self.builder(ct, team, r)
        elif et in (EntityType.SENTINEL, EntityType.GUNNER):
            p = ct.get_position()
            if self.role is None:
                self.role = "%s(%d,%d)" % (et.value, p.x, p.y)
                say(ct, self.role, "first run id %d dir %s vision_r2 %d attackable %s" % (
                    ct.get_id(), ct.get_direction().value, ct.get_vision_radius_sq(),
                    sorted((q.x, q.y) for q in ct.get_attackable_tiles())))
            if team == "A" and PART in ("sen", "gun"):
                self.turret(ct, et, p, r)
            if team == "B" and PART == "scale":
                self.b_sentinel(ct, r)

    # ------------------------------------------------------------ cores
    def core(self, ct, team, r):
        if team == "A":
            if r >= END or (self.done_round is not None and r >= self.done_round + 3):
                say(ct, "core", "resign at r%d" % r)
                ct.resign("probe done")
                return
            flags = {"scale": (0,), "sen": (1, 2, 3), "gun": (1, 2)}.get(PART, ())
            if self.done_round is None and PART != "vision" and all(ct.read_store(i) == 1 for i in flags):
                self.done_round = r
        if PART == "scale":
            say(ct, "core", "scale=%r gunner_cost=%d barrier_cost=%d units=%d" % (
                ct.get_scale_percent(), ct.get_gunner_cost(), ct.get_barrier_cost(), ct.get_unit_count()))
        if PART == "vision" and team == "A":
            self.core_vision(ct)
        if (PART in ("sen", "gun") and team == "A") or (PART == "scale" and team == "B"):
            v = ct.get_global_voltium()
            if v > 0 and ct.can_convert_ammo(v):
                a0 = ct.get_global_ammo()
                ct.convert_ammo(v)
                say(ct, "core", "convert voltium %d ammo %d->%d" % (v, a0, ct.get_global_ammo()))
        want = {"A": 0 if PART == "vision" else 1, "B": 1}[team]
        if self.spawned < want:
            p = Position(3, 3) if team == "A" else Position(12, 3)
            if ct.can_spawn(p):
                i = ct.spawn_builder(p)
                self.spawned += 1
                say(ct, "core", "spawned id %d at (%d,%d) scale=%r" % (i, p.x, p.y, ct.get_scale_percent()))

    def core_vision(self, ct):
        r = ct.get_current_round()
        if r == 0:
            near = ct.get_nearby_tiles()
            xs = sorted((q.x, q.y) for q in near)
            say(ct, "core", "vision_r2 %d nearby_tiles %d first %s last %s" % (
                ct.get_vision_radius_sq(), len(near), xs[:3], xs[-3:]))
            for name, f in (("get_nearby_entities", ct.get_nearby_entities), ("get_nearby_tiles", ct.get_nearby_tiles)):
                for d in (36, 37, 400):   # dist_sq at and beyond the vision radius (R-VIS-03)
                    try:
                        v = "%d ids/tiles" % len(f(d))
                    except GameError as e:
                        v = "GameError(%s)" % e
                    say(ct, "core", "%s(%d) -> %s" % (name, d, v))
        near = {(q.x, q.y) for q in ct.get_nearby_tiles()}
        vis = " ".join("(%d,%d):%s/%s" % (x, y, "in" if ct.is_in_vision(Position(x, y)) else "out",
                                          "listed" if (x, y) in near else "unlisted") for x, y in VIS_TILES)
        ents = []
        for i in ct.get_nearby_entities():
            q = ct.get_position(i)
            t = ct.get_entity_type(i)
            ents.append("%s:%s:(%d,%d)" % (t.value, ct.get_team(i).name, q.x, q.y))
            if t == EntityType.BUILDER_BOT and ct.get_team(i) != ct.get_team() and i not in self.enemy_ids:
                self.enemy_ids.append(i)
                say(ct, "core", "learned enemy builder id %d" % i)
        known = []
        for i in self.enemy_ids:
            try:
                q = ct.get_position(i)
                known.append("id%d hp=%d pos=(%d,%d)" % (i, ct.get_hp(i), q.x, q.y))
            except GameError as e:
                known.append("id%d GameError(%s)" % (i, e))
        say(ct, "core", "vis %s | nearby_entities [%s] | known %s" % (vis, " ".join(ents), " ".join(known) or "-"))

    # ------------------------------------------------------------ builders
    def path_step(self, ct, goals):
        """First direction of a shortest 4-way path to any tile in goals, or None."""
        me = ct.get_position()
        start = (me.x, me.y)
        if start in goals:
            return "here"

        def free(x, y):
            if not (0 <= x < W and 0 <= y < H) or (x, y) in WALLS or (x, y) in CORES:
                return False
            p = Position(x, y)
            if ct.is_in_vision(p):
                return ct.is_tile_passable(p)
            return True

        prev = {start: None}
        dq = deque([start])
        while dq:
            c = dq.popleft()
            if c in goals:
                while prev[c] != start:
                    c = prev[c]
                for d in CARD:
                    q = me.add(d)
                    if (q.x, q.y) == c:
                        return d
                return None
            for d in CARD:
                n = (c[0] + {Direction.EAST: 1, Direction.WEST: -1}.get(d, 0),
                     c[1] + {Direction.SOUTH: 1, Direction.NORTH: -1}.get(d, 0))
                if n not in prev and free(*n):
                    prev[n] = c
                    dq.append(n)
        return None

    def go(self, ct, goals):
        d = self.path_step(ct, goals)
        if d == "here":
            return True
        if d is not None and ct.can_move(d):
            ct.move(d)
            me = ct.get_position()
            return (me.x, me.y) in goals
        return False

    def builder(self, ct, team, r):
        tasks = TASKS[PART][team]
        if PART == "vision" and team == "B":
            me = ct.get_position()
            say(ct, "builder", "at (%d,%d) step %d" % (me.x, me.y, self.k))
        if self.k >= len(tasks):
            return
        kind, pos, extra = tasks[self.k]
        if kind == "watch":
            self.watch(ct, r)
            return
        if kind == "stand":
            if self.go(ct, {pos}):
                self.stay += 1
                if self.stay > extra:
                    self.k += 1
                    self.stay = 0
            if PART == "vision" and team == "B":
                me = ct.get_position()
                say(ct, "builder", "end of turn at (%d,%d)" % (me.x, me.y))
            return
        x, y = pos
        p = Position(x, y)
        adj = {(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))}
        if not self.go(ct, adj):
            return
        if kind == "attack":
            b = ct.get_tile_building_id(p) if ct.is_in_vision(p) else None
            if b is None:
                say(ct, "builder", "target (%d,%d) gone; scale=%r" % (x, y, ct.get_scale_percent()))
                self.k += 1
                return
            if ct.can_fire(p):
                h0 = ct.get_hp(b)
                kind_b = ct.get_entity_type(b).value
                t0 = ct.get_global_resources()
                ct.fire(p)
                left = ct.get_tile_building_id(p)
                try:
                    after = "%d" % ct.get_hp(b)
                except GameError as e:   # a destroyed building's id
                    after = "GameError(%s)" % e
                say(ct, "builder", "attack (%d,%d) %s hp %d->%s tile_building=%s Ti %d->%d own_scale=%r" % (
                    x, y, kind_b, h0, after, left, t0, ct.get_global_resources(), ct.get_scale_percent()))
            return
        if kind == "destroy":
            if ct.can_destroy(p):
                s0 = ct.get_scale_percent()
                ct.destroy(p)
                say(ct, "builder", "destroyed own (%d,%d): scale %r->%r gunner_cost=%d" % (
                    x, y, s0, ct.get_scale_percent(), ct.get_gunner_cost()))
                self.k += 1
            return
        can = getattr(ct, "can_build_" + kind)
        act = getattr(ct, "build_" + kind)
        args = (p,) if extra is None else (p, extra)
        if can(*args):
            s0 = ct.get_scale_percent()
            i = act(*args)
            say(ct, "builder", "built %s id %d at (%d,%d): scale %r->%r" % (kind, i, x, y, s0, ct.get_scale_percent()))
            self.k += 1

    def watch(self, ct, r):
        """scale part, A builder on (5,6): report when both buildings B attacks are gone, then flag the core."""
        a, b, c = bld(ct, 7, 5), bld(ct, 7, 8), bld(ct, 7, 10)
        say(ct, "builder", "watch (7,5)=%s (7,8)=%s (7,10)=%s scale=%r" % (
            a and a[0].value, b and b[0].value, c and c[0].value, ct.get_scale_percent()))
        if a is None and b is None and c is None and not self.done:
            self.done = True
            ct.write_store(0, 1)

    def b_sentinel(self, ct, r):
        """scale part, B's sentinel on (10,10) facing WEST: shoot A's launcher on (7,10) until it is gone."""
        t = Position(7, 10)
        b = bld(ct, 7, 10)
        if b is None or b[1] != "A" or ct.get_global_ammo() < 10 or not ct.can_fire(t):
            return
        i = ct.get_tile_building_id(t)
        h0 = ct.get_hp(i)
        res = try_fire(ct, 7, 10)
        try:
            after = "%d" % ct.get_hp(i)
        except GameError as e:
            after = "GameError(%s)" % e
        say(ct, self.role, "fire (7,10) %s hp %d->%s -> %s own_scale=%r" % (b[0].value, h0, after, res, ct.get_scale_percent()))

    # ------------------------------------------------------------ turrets (team A)
    def turret(self, ct, et, p, r):
        tiles = [(p.x + i, p.y) for i in range(1, 6 if et == EntityType.SENTINEL else 4)]
        cf = " ".join("(%d,%d):%s" % (x, y, ct.can_fire(Position(x, y))) for x, y in tiles)
        gt = ""
        if et == EntityType.GUNNER:
            t = ct.get_gunner_target()
            gt = " gunner_target=%s" % ("None" if t is None else "(%d,%d)" % (t.x, t.y))
        if self.done:
            if self.done_round is None:
                self.done_round = r
                say(ct, self.role, "next round line %s" % line(ct, tiles))
            return
        key = (et == EntityType.SENTINEL, p.y)
        need, shots = {
            (True, 6): ([((4, 6), EntityType.BARRIER, "B")], [(4, 6), (3, 6)]),
            (True, 8): ([((2, 8), EntityType.CONVEYOR, "A"), ((3, 8), EntityType.CONVEYOR, "B"),
                         ((4, 8), EntityType.BARRIER, "B")], [(4, 8)]),
            (True, 11): ([((4, 11), EntityType.BARRIER, "B")], [(4, 11)]),
            (False, 10): ([((4, 10), EntityType.BARRIER, "B")], [(4, 10)]),
            (False, 4): ([((2, 4), EntityType.CONVEYOR, "B"), ((3, 4), EntityType.BARRIER, "B")], [(3, 4), (2, 4)]),
        }[key]
        ready = all(bld(ct, x, y) == (t, tm) for (x, y), t, tm in need) and not any(
            ct.get_tile_builder_bot_id(Position(x, y)) is not None for x, y in tiles)   # no bot on the line
        if r % 10 == 0 or ready:
            say(ct, self.role, "ammo=%d can_act=%s can_fire %s%s line %s" % (
                ct.get_global_ammo(), ct.can_act(), cf, gt, line(ct, tiles)))
        if not ready or ct.get_global_ammo() < (10 if et == EntityType.SENTINEL else 4) or not ct.can_act():
            return
        shot = shots[getattr(self, "shot", 0)]
        res = try_fire(ct, *shot)
        say(ct, self.role, "fire (%d,%d) -> %s; after line %s" % (shot[0], shot[1], res, line(ct, tiles)))
        self.shot = getattr(self, "shot", 0) + 1
        if self.shot >= len(shots):
            self.done = True
            ct.write_store(FLAG[p.y], 1)   # the core resigns once every turret has flagged
