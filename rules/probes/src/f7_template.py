"""F7 probe bot. MODE is set per folder: 'idle' (core spawns one builder that never acts),
'static' (builder builds one harvester on the ore tile next to the core and keeps it),
'pulse' (builder destroys its harvester and rebuilds it every round it can),
'smart' (keeps the harvester; on rounds it would not output, destroys and rebuilds it if the rebuild is affordable).
All observations go to stderr, prefixed F7."""
import sys
from fcode import Direction, EntityType, Environment, Position

MODE = "__MODE__"
CARD = [(0, -1), (1, 0), (0, 1), (-1, 0)]
VERBOSE_UNTIL = 40


def log(*a):
    print("F7", *a, file=sys.stderr)


def core_footprint(ct, core_id):
    p = ct.get_position(core_id)
    fp = []
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            q = Position(p.x + dx, p.y + dy)
            if 0 <= q.x < ct.get_map_width() and 0 <= q.y < ct.get_map_height():
                if ct.get_tile_building_id(q) == core_id:
                    fp.append((q.x, q.y))
    return fp


def find_ore(ct, fp):
    fps = set(fp)
    for (x, y) in sorted(fp):
        for dx, dy in CARD:
            q = (x + dx, y + dy)
            if q in fps:
                continue
            if 0 <= q[0] < ct.get_map_width() and 0 <= q[1] < ct.get_map_height():
                if ct.get_tile_env(Position(*q)) == Environment.ORE_TITANIUM:
                    return q
    # fallback (far map): an ore tile orthogonally next to a spawn-ring tile but not touching the footprint
    for (x, y) in sorted(fp):
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                s = (x + dx, y + dy)
                if s in fps:
                    continue
                for ex, ey in CARD:
                    q = (s[0] + ex, s[1] + ey)
                    if q in fps or not (0 <= q[0] < ct.get_map_width() and 0 <= q[1] < ct.get_map_height()):
                        continue
                    if ct.get_tile_env(Position(*q)) == Environment.ORE_TITANIUM:
                        return q
    return None


class Player:
    def __init__(self):
        self.ore = None
        self.builds = 0
        self.destroys = 0
        self.fail = 0
        self.spawned = False
        self.last = 0

    def run(self, ct):
        try:
            self._run(ct)
        except Exception as e:  # never die
            log("EXC", type(e).__name__, e)

    def _run(self, ct):
        r = ct.get_current_round()
        et = ct.get_entity_type()
        if et == EntityType.CORE:
            if r < VERBOSE_UNTIL or r % 50 == 0 or r >= 997:
                log("core r=%d mode=%s ti=%d scale=%s hcost=%d" % (r, MODE, ct.get_global_resources(),
                    ct.get_scale_percent(), ct.get_harvester_cost()))
            if not self.spawned:
                me = ct.get_id()
                fp = core_footprint(ct, me)
                ore = find_ore(ct, fp)
                log("core r=%d footprint=%s ore=%s" % (r, sorted(fp), ore))
                for dx, dy in CARD:
                    q = Position(ore[0] + dx, ore[1] + dy)
                    if ct.can_spawn(q):
                        ct.spawn_builder(q)
                        self.spawned = True
                        log("core r=%d spawned builder at %s ti_after=%d" % (r, (q.x, q.y), ct.get_global_resources()))
                        break
            return
        if et != EntityType.BUILDER_BOT:
            return
        p = ct.get_position()
        if self.ore is None:
            for dx, dy in CARD:
                q = Position(p.x + dx, p.y + dy)
                if 0 <= q.x < ct.get_map_width() and 0 <= q.y < ct.get_map_height() \
                        and ct.get_tile_env(q) == Environment.ORE_TITANIUM:
                    self.ore = q
            log("bot r=%d pos=%s ore=%s" % (r, (p.x, p.y), (self.ore.x, self.ore.y) if self.ore else None))
        ore = self.ore
        verbose = r < VERBOSE_UNTIL or r % 50 == 0 or r >= 997
        ti0 = ct.get_global_resources()
        bid = ct.get_tile_building_id(ore)
        line = "bot r=%d mode=%s ti_start=%d hcost=%d scale=%s acd=%d bld=%s" % (
            r, MODE, ti0, ct.get_harvester_cost(), ct.get_scale_percent(), ct.get_action_cooldown(),
            None if bid is None else str(ct.get_entity_type(bid)))
        if MODE == "idle":
            if verbose:
                log(line)
            return
        if MODE == "smart" and bid is not None:
            # keep the harvester on rounds it outputs by itself (built at self.last, outputs last+4k: hypothesis
            # checked in the replay); otherwise destroy + rebuild when the rebuild is affordable
            due = (r - self.last) % 4 == 0
            if not due and ti0 >= ct.get_harvester_cost():
                cd = ct.can_destroy(ore)
                if cd:
                    ct.destroy(ore)
                    self.destroys += 1
                line += " can_destroy=%s ti_after_destroy=%d" % (cd, ct.get_global_resources())
            else:
                line += " keep due=%s" % due
        if MODE == "pulse" and bid is not None:
            cd = ct.can_destroy(ore)
            if cd:
                ct.destroy(ore)
                self.destroys += 1
            line += " can_destroy=%s ti_after_destroy=%d bld_after=%s hcost_after_destroy=%d" % (
                cd, ct.get_global_resources(), ct.get_tile_building_id(ore), ct.get_harvester_cost())
        if ct.get_tile_building_id(ore) is None:
            cb = ct.can_build_harvester(ore)
            if cb:
                ct.build_harvester(ore)
                self.builds += 1
                self.last = r
            else:
                self.fail += 1
            line += " can_build=%s ti_after_build=%d" % (cb, ct.get_global_resources())
        line += " builds=%d destroys=%d fails=%d" % (self.builds, self.destroys, self.fail)
        if verbose:
            log(line)
