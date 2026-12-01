"""Review probe bot (never submit; docs/review-arg12c-2026-11-27.md): does a Builder Bot's self_destruct() take its +20 off
our cost scale, and does a builder killed some other way? (docs/florent-docs.md:1334 "destroying an entity removes its
contribution again"; the register has R-DES-01 for buildings, R-SCALE-04/05 for enemy kills of buildings, nothing for
builders.) Run as both teams on rules/probes/maps/dev_open12.map26. A's core spawns builders on (4,3) and (4,2); the one on
(4,3) self-destructs on its 3rd run. Both cores print get_scale_percent(), get_builder_bot_cost() and get_unit_count()
every round; A resigns at r12. Lines start SD."""
import sys
from fcode import EntityType, Position, Team


def say(ct, *a):
    print("SD", "r=%d" % ct.get_current_round(), "A" if ct.get_team() == Team.A else "B", *a, file=sys.stderr)


class Player:
    def __init__(self):
        self.n = 0
        self.runs = 0
        self.spawned = 0

    def run(self, ct):
        try:
            self.body(ct)
        except Exception as e:
            say(ct, "uncaught %s(%s)" % (type(e).__name__, e))

    def body(self, ct):
        et = ct.get_entity_type()
        r = ct.get_current_round()
        a = ct.get_team() == Team.A
        if et == EntityType.CORE:
            say(ct, "core scale=%r builder_cost=%d units=%d ti=%d" % (ct.get_scale_percent(), ct.get_builder_bot_cost(),
                                                                       ct.get_unit_count(), ct.get_global_resources()))
            if a and r >= 12:
                ct.resign("probe done")
                return
            if a and self.spawned < 2:
                p = Position(*((4, 3), (4, 2))[self.spawned])
                if ct.can_spawn(p):
                    ct.spawn_builder(p)
                    self.spawned += 1
                    say(ct, "core spawned at (%d,%d) scale now %r" % (p.x, p.y, ct.get_scale_percent()))
        elif et == EntityType.BUILDER_BOT:
            self.runs += 1
            p = ct.get_position()
            if a and (p.x, p.y) == (4, 3) and self.runs == 3:
                say(ct, "builder (4,3) self_destruct; scale before %r" % ct.get_scale_percent())
                ct.self_destruct()
