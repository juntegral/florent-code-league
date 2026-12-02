"""Turn-order probe: logs, per unit and round, what it sees of things done earlier in the same round."""
from fcode import Direction, EntityType, Position

D4 = [Direction.NORTH, Direction.EAST, Direction.SOUTH, Direction.WEST]


class Player:
    def __init__(self, *a):
        self.n = 0

    def run(self, ct):
        r = ct.get_current_round()
        me = ct.get_id()
        tm = ct.get_team()
        et = ct.get_entity_type()
        if r > 8:
            return
        p = ct.get_position()
        # what do I see this round: all builders and buildings in vision with positions
        seen_b = []
        for u in ct.get_nearby_units():
            if ct.get_entity_type(u) == EntityType.BUILDER_BOT:
                q = ct.get_position(u)
                seen_b.append("%s%d@%d,%d" % ("me" if ct.get_team(u) == tm else "op", u % 1000, q.x, q.y))
        seen_k = []
        for b in ct.get_nearby_buildings():
            k = ct.get_entity_type(b)
            if k in (EntityType.BARRIER, EntityType.CONVEYOR):
                q = ct.get_position(b)
                seen_k.append("%s%s@%d,%d" % ("me" if ct.get_team(b) == tm else "op", "W" if k == EntityType.BARRIER else "c", q.x, q.y))
        s0 = ct.read_store(0)
        print("ORD r%d %s id%d %s at %d,%d store0=%d ti=%d bots=%s blds=%s" % (
            r, tm, me % 1000, "core" if et == EntityType.CORE else "bot", p.x, p.y, s0, ct.get_global_resources(),
            ",".join(sorted(seen_b)), ",".join(sorted(seen_k))))
        if et == EntityType.CORE:
            if r in (1, 2):
                for dx in range(-1, 3):
                    for dy in range(-1, 3):
                        q = Position(p.x + dx, p.y + dy)
                        if ct.can_spawn(q):
                            ct.spawn_builder(q)
                            return
            return
        # builders: write store = my id%1000*100 + round, then act (build barrier or move) and log after
        ct.write_store(0, (me % 1000) * 100 + r)
        if r % 2 == 0:
            for d in D4:
                q = p.add(d) if hasattr(p, "add") else Position(p.x + (d == Direction.EAST) - (d == Direction.WEST), p.y + (d == Direction.SOUTH) - (d == Direction.NORTH))
                if ct.can_build_barrier(q):
                    ct.build_barrier(q)
                    print("ORD r%d %s id%d BUILT barrier %d,%d" % (r, tm, me % 1000, q.x, q.y))
                    return
        else:
            for d in D4:
                if ct.can_move(d):
                    ct.move(d)
                    q = ct.get_position()
                    print("ORD r%d %s id%d MOVED to %d,%d" % (r, tm, me % 1000, q.x, q.y))
                    return
