"""F2 probe: the CORE spawns one builder on round 1, then raises an uncaught
exception in run() on round 3. The builder only logs (never crashes)."""
import sys
from fcode import Controller, EntityType

CRASH_ROUND = 3


class Player:
    def __init__(self):
        self.spawned = False

    def run(self, ct: Controller) -> None:
        r = ct.get_current_round()
        t = ct.get_team()
        et = ct.get_entity_type()
        if et == EntityType.CORE:
            if r <= 6 or r % 100 == 0:
                print(f"[corecrash] team={t} CORE id={ct.get_id()} round={r} alive", file=sys.stderr)
            if not self.spawned:
                for pos in ct.get_nearby_tiles(dist_sq=2):
                    if ct.can_spawn(pos):
                        ct.spawn_builder(pos)
                        self.spawned = True
                        break
            if r == CRASH_ROUND:
                print(f"[corecrash] team={t} CORE raising at round={r}", file=sys.stderr)
                raise RuntimeError("F2 probe: deliberate uncaught exception in CORE run()")
        elif et == EntityType.BUILDER_BOT:
            if r <= 8 or r % 100 == 0:
                print(f"[corecrash] team={t} BUILDER id={ct.get_id()} round={r} alive", file=sys.stderr)
