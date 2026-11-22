"""Review probe (selection-argument-5 section 13 item 1, P-S5-4): which tiles does a Core's vision cover?
Round 1 only: the core prints its get_position(), the offsets (dx, dy) of get_nearby_tiles() relative to that anchor,
and is_in_vision() for every offset in [-8, 9]^2 that lies on the map. Nothing else is done."""
import sys
from fcode import Controller, EntityType, Position


class Player:
    def __init__(self):
        self.done = False

    def run(self, ct: Controller) -> None:
        if ct.get_entity_type() != EntityType.CORE or self.done:
            return
        self.done = True
        p = ct.get_position()
        near = sorted((t.x - p.x, t.y - p.y) for t in ct.get_nearby_tiles())
        print("VIS anchor %d %d team %s r2 %d" % (p.x, p.y, ct.get_team(), ct.get_vision_radius_sq()), file=sys.stderr)
        print("VIS nearby %s" % (near,), file=sys.stderr)
        inv = []
        for dx in range(-8, 10):
            for dy in range(-8, 10):
                x, y = p.x + dx, p.y + dy
                try:
                    if ct.is_in_vision(Position(x, y)):
                        inv.append((dx, dy))
                except Exception as e:
                    pass
        print("VIS isinv %s" % (sorted(inv),), file=sys.stderr)
