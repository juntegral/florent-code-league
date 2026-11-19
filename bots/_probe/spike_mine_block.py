"""Threat bot (never submit), variant of spike_mine.py: "blocking" (docs/strategy-v4.md section 3, step 0 iii).
Everything as spike_mine.py, except that when an enemy chain tile next to one of my forward spikes is cut (the
building is gone and the tile is empty), the attacker puts a barrier on that tile so the chain cannot be rebuilt there
(barriers block movement and building, docs/florent-docs.md "Barrier"). Up to 8 barriers per attacker."""
from fcode import Direction, Environment

from spike_mine import Player as _Base

DIRS = (Direction.NORTH, Direction.EAST, Direction.SOUTH, Direction.WEST)


class Player(_Base):
    def extra(self, ct, pos):
        self.barriers = getattr(self, "barriers", 0)
        if self.barriers >= 8 or not self.cut_targets:
            return False
        for t in list(self.cut_targets):
            if not ct.is_in_vision(t):
                continue
            if ct.get_tile_building_id(t) is not None:
                continue                      # still standing (or rebuilt by its owner): the spike keeps hitting it
            if not ct.is_tile_empty(t) or ct.get_tile_env(t) != Environment.EMPTY:
                self.cut_targets.remove(t)
                continue
            if abs(pos.x - t.x) + abs(pos.y - t.y) == 1:
                if ct.can_build_barrier(t):
                    ct.build_barrier(t)
                    self.barriers += 1
                    self.cut_targets.remove(t)
                return True
            self.step_to(ct, t)
            return True
        return False
