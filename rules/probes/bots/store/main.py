"""Rule probe (never a competition bot): shared store limits and write order, can_heal on a full core, map width.
Prints `ST r=<round> <team> <type> ...` lines on stderr and resigns at round 6.
  r0 core: map width/height; spawns one builder.
  r2 core writes slot 13 = 1, then reads slot 13 and slot 12 in the same turn (is a write visible at once?).
  r2 builder (runs after the core): writes slot 13 = 2, slot 14 = 111 then 222; can_heal on the full-HP core.
  r3 core reads slots 13 and 14.
  r4 builder writes 2**32 - 1, 2**32 and -1 to slot 12 and logs the exception types.
  r5 core reads slot 12."""
import sys

from fcode import Controller, EntityType, Position, Team


def log(ct, msg):
    t = "A" if ct.get_team() == Team.A else "B"
    print("ST r=%d %s %s %s" % (ct.get_current_round(), t, ct.get_entity_type().value, msg), file=sys.stderr)


class Player:
    def __init__(self):
        self.spawned = False

    def run(self, ct: Controller) -> None:
        try:
            self.step(ct)
        except Exception as e:
            log(ct, "EXC %s: %s" % (type(e).__name__, e))

    def step(self, ct):
        r = ct.get_current_round()
        if ct.get_entity_type() == EntityType.CORE:
            if r == 0:
                log(ct, "map %dx%d core=(%d,%d)" % (ct.get_map_width(), ct.get_map_height(), ct.get_position().x, ct.get_position().y))
            if not self.spawned:
                c = ct.get_position()
                p = Position(c.x + 2, c.y)  # east of the 2x2 footprint, orthogonally next to its tile (c.x+1, c.y)
                if ct.can_spawn(p):
                    ct.spawn_builder(p)
                    self.spawned = True
            if r == 2:
                ct.write_store(13, 1)
                log(ct, "wrote 13=1; same-turn read store[13]=%d" % ct.read_store(13))
            if r in (3, 5):
                log(ct, "store[12]=%d store[13]=%d store[14]=%d" % (ct.read_store(12), ct.read_store(13), ct.read_store(14)))
            if r == 6:
                ct.resign("store probe done")
            return
        if ct.get_entity_type() != EntityType.BUILDER_BOT:
            return
        if r == 2:
            ct.write_store(13, 2)
            ct.write_store(14, 111)
            ct.write_store(14, 222)
            me = ct.get_position()
            core = None
            for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                p = Position(me.x + d[0], me.y + d[1])
                b = ct.get_tile_building_id(p) if ct.is_in_vision(p) else None
                if b is not None and ct.get_entity_type(b) == EntityType.CORE:
                    core = (p, b)
            if core:
                log(ct, "wrote 13=2, 14=111, 14=222; core hp=%d can_heal(core tile)=%s" % (ct.get_hp(core[1]), ct.can_heal(core[0])))
            else:
                log(ct, "wrote 13=2, 14=111, 14=222; no core tile orthogonally adjacent")
        if r == 4:
            for v in (2 ** 32 - 1, 2 ** 32, -1):
                try:
                    ct.write_store(12, v)
                    log(ct, "write_store(12, %d) accepted" % v)
                except Exception as e:
                    log(ct, "write_store(12, %d) raised %s" % (v, type(e).__name__))
