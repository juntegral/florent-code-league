"""Rule probe bot for docs/rules-audit.md (never a competition bot). Scenario = env PX.
Each unit follows a fixed step list and prints `PX ...` lines on stderr."""
import os
import sys

from fcode import Controller, Direction, EntityType, Environment, GameError, Position, Team

SC = os.environ.get("PX", "g1")
N, E, S, W = Direction.NORTH, Direction.EAST, Direction.SOUTH, Direction.WEST
CARD = (N, E, S, W)
ALL8 = (N, Direction.NORTHEAST, E, Direction.SOUTHEAST, S, Direction.SOUTHWEST, W, Direction.NORTHWEST)
P = Position


def tname(ct):
    return "A" if ct.get_team() == Team.A else "B"


def log(ct, me, msg):
    print("PX r=%d %s %s#%s %s" % (ct.get_current_round(), tname(ct), ct.get_entity_type().value, me.idx, msg), file=sys.stderr)


def tile(ct, p):
    """Text description of what this unit sees on tile p."""
    if p.x < 0 or p.y < 0 or p.x >= ct.get_map_width() or p.y >= ct.get_map_height():
        return "(%d,%d)=offmap" % p
    if not ct.is_in_vision(p):
        return "(%d,%d)=unseen" % p
    s = "(%d,%d)=%s" % (p.x, p.y, ct.get_tile_env(p).value)
    b = ct.get_tile_building_id(p)
    if b is not None:
        s += " bld[%s %s hp%d]" % (ct.get_entity_type(b).value, "A" if ct.get_team(b) == Team.A else "B", ct.get_hp(b))
    u = ct.get_tile_builder_bot_id(p)
    if u is not None:
        s += " bot[%s hp%d]" % ("A" if ct.get_team(u) == Team.A else "B", ct.get_hp(u))
    return s


def cds(ct):
    return "acd=%d mcd=%d can_act=%s" % (ct.get_action_cooldown(), ct.get_move_cooldown(), ct.can_act())


def call(ct, me, name, *a):
    """Call a controller method, log the result or the error, return the result (None on error)."""
    try:
        v = getattr(ct, name)(*a)
        log(ct, me, "%s%s -> %s" % (name, tuple(str(x) if not isinstance(x, Position) else "(%d,%d)" % x for x in a), v))
        return v
    except Exception as e:
        log(ct, me, "%s%s RAISED %s: %s" % (name, tuple(str(x) if not isinstance(x, Position) else "(%d,%d)" % x for x in a), type(e).__name__, e))
        return None


import scen  # noqa: E402  (scenario tables; separate file in this folder)


class Player:
    def __init__(self):
        self.idx = "-"
        self.steps = None
        self.i = 0
        self.spawned = 0
        self.mem = {}

    def run(self, ct: Controller) -> None:
        if SC == "g10" and ct.get_team() == Team.B and ct.get_entity_type() == EntityType.CORE and ct.get_current_round() == 5:
            print("PX r=5 B core raising an uncaught exception on purpose", file=sys.stderr)
            raise RuntimeError("probe: uncaught exception in the core")
        try:
            et = ct.get_entity_type()
            if et == EntityType.CORE:
                self.core(ct)
            elif et == EntityType.BUILDER_BOT:
                self.bot(ct)
            else:
                f = scen.TURRET.get((SC, tname(ct), et.value)) or scen.TURRET.get((SC, et.value))
                if f:
                    f(ct, self)
        except Exception as e:
            log(ct, self, "EXC %s: %s" % (type(e).__name__, e))

    def core(self, ct):
        r = ct.get_current_round()
        hook = scen.CORE.get(SC)
        if hook:
            hook(ct, self)
        plan = scen.SPAWN.get((SC, tname(ct)), [])
        if self.spawned < len(plan) and r >= plan[self.spawned][0]:
            want = plan[self.spawned][1]
            if ct.can_spawn(want):
                ct.write_store(15, self.spawned)
                nid = ct.spawn_builder(want)
                log(ct, self, "spawned idx %d id %d at (%d,%d) Ti now %d scale %s units %d" % (
                    self.spawned, nid, want.x, want.y, ct.get_global_resources(), ct.get_scale_percent(), ct.get_unit_count()))
                self.spawned += 1
            elif r % 10 == 0:
                log(ct, self, "cannot spawn at (%d,%d): %s Ti=%d cost=%d" % (want.x, want.y, tile(ct, want), ct.get_global_resources(), ct.get_builder_bot_cost()))

    def bot(self, ct):
        r = ct.get_current_round()
        if self.steps is None:
            self.idx = ct.read_store(15)
            self.steps = scen.BOT.get((SC, tname(ct), self.idx), [])
            log(ct, self, "first run pos=(%d,%d) id=%d %s" % (ct.get_position().x, ct.get_position().y, ct.get_id(), cds(ct)))
        for _ in range(6):
            if self.i >= len(self.steps):
                return
            st = self.steps[self.i]
            k = st[0]
            if k == "wait":
                if r < st[1]:
                    return
                self.i += 1
            elif k == "go":
                if ct.get_position() == st[1]:
                    self.i += 1
                    continue
                self.step_to(ct, st[1])
                return
            elif k == "do":
                res = st[1](ct, self)
                if res == "stay":
                    return
                self.i += 1
                if res == "end":
                    return

    def step_to(self, ct, target):
        pos = ct.get_position()
        d = pos.cardinal_direction_to(target)
        order = [d] + [c for c in CARD if c not in (d, d.opposite())] + [d.opposite()]
        for c in order:
            if ct.can_move(c):
                ct.move(c)
                return
