"""Rule probe (never submit): what the Core gets from get_hp(id) for a far own builder and for a dead one. dev_big20."""
import sys
from fcode import Direction, EntityType, GameError, Team


def say(ct, *a):
    print("DP", ct.get_current_round(), ct.get_team(), *a, file=sys.stderr)


class Player:
    def __init__(self):
        self.ids = []

    def run(self, ct):
        try:
            r = ct.get_current_round()
            if ct.get_team() != Team.A:
                return
            if ct.get_entity_type() == EntityType.CORE:
                if not self.ids:
                    for t in ct.get_nearby_tiles(2):
                        if ct.can_spawn(t):
                            self.ids.append(ct.spawn_builder(t))
                            break
                if r in (0, 12, 19, 20, 21, 25):
                    for i in self.ids:
                        try:
                            say(ct, "get_hp", ct.get_hp(i), "pos", ct.get_position(i), "units", ct.get_unit_count())
                        except Exception as e:
                            say(ct, "raises", type(e).__name__, str(e)[:100], "units", ct.get_unit_count())
            else:
                if r < 18:
                    for d in (Direction.EAST, Direction.SOUTH, Direction.EAST, Direction.SOUTH):
                        if ct.can_move(d):
                            ct.move(d)
                            break
                elif r == 19:
                    say(ct, "self_destruct at", ct.get_position())
                    ct.self_destruct()
        except GameError as e:
            say(ct, "GameError", e)
