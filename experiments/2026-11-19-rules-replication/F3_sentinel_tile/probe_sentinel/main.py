"""F3 probe: does a Sentinel shot hit only the targeted tile? can_fire / ammo on an empty tile.

Layout (team A coords; team B mirrors x -> W-1-x, EAST <-> WEST), map maps/sent16x8.map26:
  core anchor (1,1); builder spawned at (3,2); Voltium harvester at (3,1) feeding the core;
  Sentinel at (4,4) facing EAST -> line (5,4) (6,4) (7,4) (8,4) (9,4);
  own conveyors at (6,4),(7,4); enemy (mirrored) conveyors land at (9,4),(8,4); (5,4) stays empty.
Sentinel phases: 1 fire at empty (5,4); 2 fire at near enemy (8,4); 3 fire at far enemy (9,4);
  4 fire at own (7,4) if can_fire allows. Every observation goes to stderr with prefix F3.
"""
import sys

from fcode import Direction, EntityType, Position


def log(ct, *a):
    print("F3 r=%d team=%s %s %s" % (ct.get_current_round(), ct.get_team().name, ct.get_entity_type().name,
                                     " ".join(str(x) for x in a)), file=sys.stderr)


class Player:
    def __init__(self):
        self.step = 0
        self.phase = 0
        self.last_fire_round = -10
        self.done_round = None
        self.spawned = False

    # --- geometry
    def setup(self, ct):
        self.W = ct.get_map_width()
        cx = None
        if ct.get_entity_type() == EntityType.CORE:
            cx = ct.get_position().x
        self.side_a = None

    def X(self, x):
        return x if self.side_a else self.W - 1 - x

    def P(self, x, y):
        return Position(self.X(x), y)

    def D(self, d):
        if self.side_a:
            return d
        return {Direction.EAST: Direction.WEST, Direction.WEST: Direction.EAST}.get(d, d)

    def run(self, ct):
        try:
            self._run(ct)
        except Exception as e:  # never die
            log(ct, "EXC", repr(e))

    def _run(self, ct):
        if not hasattr(self, "W"):
            self.W = ct.get_map_width()
            p = ct.get_position()
            self.side_a = p.x < self.W // 2
        t = ct.get_entity_type()
        if t == EntityType.CORE:
            self.core(ct)
        elif t == EntityType.BUILDER_BOT:
            self.builder(ct)
        elif t == EntityType.SENTINEL:
            self.sentinel(ct)

    def core(self, ct):
        if ct.get_current_round() == 0:
            log(ct, "core_pos", ct.get_position(), "side_a", self.side_a, "ti", ct.get_global_resources())
        if not self.spawned:
            sp = self.P(3, 2)
            if ct.can_spawn(sp):
                ct.spawn_builder(sp)
                self.spawned = True
                log(ct, "spawned_at", sp)
        v = ct.get_global_voltium()
        if v > 0 and ct.can_convert_ammo(v):
            a0 = ct.get_global_ammo()
            ct.convert_ammo(v)
            log(ct, "convert voltium", v, "ammo", a0, "->", ct.get_global_ammo())

    def builder(self, ct):
        N, S, E = Direction.NORTH, Direction.SOUTH, self.D(Direction.EAST)
        plan = [
            ("harv", self.P(3, 1)),
            ("move", S), ("move", S),
            ("sent", self.P(4, 4), E),
            ("move", S), ("move", E), ("move", E), ("move", E),
            ("conv", self.P(6, 4)),
            ("move", E),
            ("conv", self.P(7, 4)),
            ("move", S),
        ]
        if self.step >= len(plan):
            return
        st = plan[self.step]
        k = st[0]
        ok = False
        if k == "harv" and ct.can_build_harvester(st[1]):
            ct.build_harvester(st[1]); ok = True
        elif k == "move" and ct.can_move(st[1]):
            ct.move(st[1]); ok = True
        elif k == "sent" and ct.can_build_sentinel(st[1], st[2]):
            ct.build_sentinel(st[1], st[2]); ok = True
        elif k == "conv" and ct.can_build_conveyor(st[1], N):
            ct.build_conveyor(st[1], N); ok = True
        if ok:
            log(ct, "did", k, st[1:], "now_at", ct.get_position())
            self.step += 1

    def snap(self, ct, tag):
        parts = []
        for name, (x, y) in [("E5", (5, 4)), ("own6", (6, 4)), ("own7", (7, 4)), ("en8", (8, 4)), ("en9", (9, 4)),
                             ("x10", (10, 4))]:
            pos = self.P(x, y)
            bid = ct.get_tile_building_id(pos) if ct.is_in_vision(pos) else "novis"
            hp = ct.get_hp(bid) if isinstance(bid, int) else None
            tm = ct.get_team(bid).name if isinstance(bid, int) else None
            parts.append("%s%s:id=%s,team=%s,hp=%s" % (name, tuple(pos), bid, tm, hp))
        log(ct, tag, "ammo=%d" % ct.get_global_ammo(), " ".join(parts))

    def sentinel(self, ct):
        r = ct.get_current_round()
        tiles = {"E5": self.P(5, 4), "own6": self.P(6, 4), "own7": self.P(7, 4), "en8": self.P(8, 4),
                 "en9": self.P(9, 4), "x10_outrange": self.P(10, 4), "off_line(5,3)": self.P(5, 3)}
        if not hasattr(self, "announced"):
            self.announced = True
            log(ct, "sentinel at", ct.get_position(), "dir", ct.get_direction(ct.get_id()),
                "attackable", sorted(tuple(p) for p in ct.get_attackable_tiles()))
        ready = all(isinstance(ct.get_tile_building_id(tiles[k]), int) for k in ("own6", "own7", "en8", "en9"))
        if self.phase > 0 or ready:
            self.snap(ct, "snap_start")
        if not ready and self.phase == 0:
            return
        if self.phase >= 4:
            if self.done_round is None:
                self.done_round = r
            if self.side_a and r >= self.done_round + 4:
                log(ct, "resigning")
                ct.resign("F3 probe done")
            return
        if r - self.last_fire_round < 3:   # leave a full observation round between shots
            return
        target_name = ["E5", "en8", "en9", "own7"][self.phase]
        tgt = tiles[target_name]
        cf = {k: ct.can_fire(p) for k, p in tiles.items()}
        a0 = ct.get_global_ammo()
        log(ct, "phase", self.phase + 1, "target", target_name, tuple(tgt), "can_act", ct.can_act(),
            "ammo_before", a0, "can_fire", cf)
        if a0 < 10 or not ct.can_act():
            return
        try:
            ct.fire(tgt)
            log(ct, "FIRED at", target_name, tuple(tgt), "ammo", a0, "->", ct.get_global_ammo())
        except Exception as e:
            log(ct, "fire raised", repr(e), "ammo", a0, "->", ct.get_global_ammo())
        self.snap(ct, "snap_after_fire")
        self.last_fire_round = r
        self.phase += 1
