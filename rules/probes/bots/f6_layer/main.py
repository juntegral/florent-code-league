"""F6 probe, layer side. Canonical frame: this team is west (core anchor (1,3) on 12x8); mirrored if our core is east.
Builder lays a mine T=(6,6) for the prober's builder to test, then 8 mines on the ring around the prober's spike S=(6,1),
then parks at (5,4) and logs what its own team sees on T and the ring (own team sees own mines)."""
import sys
import traceback

from fcode import Direction, EntityType, Position

T = (6, 6)
RING = [(5, 0), (6, 0), (7, 0), (5, 1), (7, 1), (5, 2), (6, 2), (7, 2)]
PLAN = [
    ("goto", (5, 6), "xy"), ("mine", "E"),
    ("goto", (5, 0), "yx"), ("mine", "E"),
    ("goto", (4, 0), "xy"), ("mine", "E"),
    ("goto", (4, 1), "xy"), ("mine", "E"),
    ("goto", (4, 2), "xy"), ("mine", "E"),
    ("goto", (4, 3), "xy"), ("goto", (6, 3), "xy"), ("mine", "N"),
    ("goto", (7, 3), "xy"), ("mine", "N"),
    ("goto", (8, 3), "xy"), ("goto", (8, 1), "xy"), ("mine", "W"),
    ("goto", (8, 0), "xy"), ("mine", "W"),
    ("goto", (8, 4), "yx"), ("goto", (5, 4), "xy"), ("park",),
]


def log(*a):
    print(*a, file=sys.stderr, flush=True)


class Player:
    def __init__(self):
        self.step = 0
        self.mirror = None
        self.last = None
        self.spawned = False

    def P(self, ct, xy):
        x, y = xy
        if self.mirror:
            x = ct.get_map_width() - 1 - x
        return Position(x, y)

    def D(self, c):
        if self.mirror:
            c = {"E": "W", "W": "E"}.get(c, c)
        return {"N": Direction.NORTH, "S": Direction.SOUTH, "E": Direction.EAST, "W": Direction.WEST}[c]

    def run(self, ct):
        try:
            self._run(ct)
        except Exception:
            log("R%d LAYER EXC %s" % (ct.get_current_round(), traceback.format_exc()))

    def _run(self, ct):
        r = ct.get_current_round()
        et = ct.get_entity_type()
        if et == EntityType.CORE:
            if self.spawned:
                return
            me = ct.get_position()
            mirror = me.x > ct.get_map_width() // 2
            # spawn toward the middle
            cands = []
            for dx in range(-1, 3):
                for dy in range(-1, 3):
                    p = Position(me.x + dx, me.y + dy)
                    cands.append(p)
            cands.sort(key=lambda p: (-(p.x) if not mirror else p.x))
            for p in cands:
                if ct.can_spawn(p):
                    ct.spawn_builder(p)
                    self.spawned = True
                    log("R%d LAYER core at %s team=%s spawned builder at %s" % (r, me, ct.get_team(), p))
                    return
            return
        if et != EntityType.BUILDER_BOT:
            return
        if self.mirror is None:
            self.mirror = ct.get_position().x > ct.get_map_width() // 2
            log("R%d LAYER builder mirror=%s" % (r, self.mirror))
        self._observe(ct, r)
        if self.step >= len(PLAN):
            return
        s = PLAN[self.step]
        pos = ct.get_position()
        if s[0] == "goto":
            tgt = self.P(ct, s[1])
            if pos == tgt:
                self.step += 1
                s = PLAN[self.step]
            else:
                dx, dy = tgt.x - pos.x, tgt.y - pos.y
                order = s[2]
                d = None
                for ax in order:
                    if ax == "x" and dx:
                        d = Direction.EAST if dx > 0 else Direction.WEST
                        break
                    if ax == "y" and dy:
                        d = Direction.SOUTH if dy > 0 else Direction.NORTH
                        break
                if d is not None and ct.can_move(d):
                    ct.move(d)
                return
        if s[0] == "mine":
            tp = pos.add(self.D(s[1]))
            if ct.can_build_mine(tp):
                mid = ct.build_mine(tp)
                log("R%d LAYER built mine id=%s at %s (stand %s) ti=%d" % (r, mid, tp, pos, ct.get_global_resources()))
                self.step += 1
            return
        if s[0] == "park":
            log("R%d LAYER parked at %s" % (r, pos))
            self.step += 1

    def _observe(self, ct, r):
        if r > 160:
            return
        parts = []
        for name, xy in [("T", T)] + [("ring%d%d" % c, c) for c in RING]:
            p = self.P(ct, xy)
            if not ct.is_in_vision(p):
                parts.append("%s@%d,%d:?" % (name, p.x, p.y))
                continue
            bid = ct.get_tile_building_id(p)
            if bid is None:
                parts.append("%s@%d,%d:none" % (name, p.x, p.y))
            else:
                parts.append("%s@%d,%d:%s/%s/hp%d" % (name, p.x, p.y, ct.get_entity_type(bid).name, bid, ct.get_hp(bid)))
        st = " ".join(parts)
        if st != self.last:
            log("R%d LAYER own-view pos=%s %s" % (r, ct.get_position(), st))
            self.last = st
