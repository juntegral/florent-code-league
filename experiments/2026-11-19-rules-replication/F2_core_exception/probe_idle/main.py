"""F2 probe: control opponent. CORE spawns one builder on round 1; nothing
ever raises. All units log sparsely."""
import sys
from fcode import Controller, EntityType


class Player:
    def __init__(self):
        self.spawned = False

    def run(self, ct: Controller) -> None:
        r = ct.get_current_round()
        t = ct.get_team()
        et = ct.get_entity_type()
        if et == EntityType.CORE:
            if r <= 6 or r % 100 == 0:
                print(f"[idle] team={t} CORE id={ct.get_id()} round={r} alive", file=sys.stderr)
            if not self.spawned:
                for pos in ct.get_nearby_tiles(dist_sq=2):
                    if ct.can_spawn(pos):
                        ct.spawn_builder(pos)
                        self.spawned = True
                        break
        elif et == EntityType.BUILDER_BOT:
            if r <= 8 or r % 100 == 0:
                print(f"[idle] team={t} BUILDER id={ct.get_id()} round={r} alive", file=sys.stderr)
