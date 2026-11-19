"""Threat bot (never submit), variant of spike_mine.py: "repairing" (docs/strategy-v4.md section 3, step 0 iii).
Everything as spike_mine.py, except that the second attacker, once it has built a forward spike, stays beside it on an
orthogonal tile and heals it whenever it is hurt (4 HP for 1 Ti, R-HEAL-01). It goes back to work if that spike dies.
A spike only hits enemies (R-SPK-01, R-SPK-03), so standing beside my own spike is safe."""
from fcode import Direction

from spike_mine import Player as _Base

DIRS = (Direction.NORTH, Direction.EAST, Direction.SOUTH, Direction.WEST)


class Player(_Base):
    def extra(self, ct, pos):
        if self.role != 2 or not self.my_spikes:
            return False
        s = self.my_spikes[-1]
        if ct.is_in_vision(s):
            b = ct.get_tile_building_id(s)
            if b is None or ct.get_team(b) != ct.get_team():
                self.my_spikes.pop()          # it died: back to the plain behaviour
                return False
        if abs(pos.x - s.x) + abs(pos.y - s.y) != 1:
            W, H = ct.get_map_width(), ct.get_map_height()
            spots = [s.add(d) for d in DIRS]     # orthogonal neighbours of the spike, nearest first
            spots = [q for q in spots if 0 <= q.x < W and 0 <= q.y < H and (q.x, q.y) not in self.wall]
            if not spots:
                self.my_spikes.pop()
                return False
            self.step_to(ct, min(spots, key=lambda q: q.distance_squared(pos)))
            return True
        if ct.can_heal(s):
            ct.heal(s)
        return True
