"""F6 probe, prober side. Canonical frame: this team is east (core anchor (9,3) on 12x8); mirrored if our core is west.
Builder builds a Spike at S=(6,1) from (7,1), then stands at (7,6) next to the enemy mine T=(6,6) and logs
is_tile_empty / can_build_barrier / can_fire / get_tile_building_id / is_tile_passable on T and three control tiles,
attacks T three times from round 90, and at round 105 tries one attack on an empty control tile.
The Spike strikes once at round 120 (target ring tile (7,1)) and logs its view of the 8 ring tiles."""
import sys
import traceback

from fcode import Direction, EntityType, Position

T = (6, 6)
CTRL = [("N", (7, 5)), ("S", (7, 7)), ("E", (8, 6))]
S = (6, 1)
RING = [(5, 0), (6, 0), (7, 0), (5, 1), (7, 1), (5, 2), (6, 2), (7, 2)]
PLAN = [
    ("goto", (7, 1), "xy"), ("spike", "W"),
    ("goto", (8, 1), "xy"), ("goto", (8, 6), "xy"), ("goto", (7, 6), "xy"), ("probe",),
]
ATTACK_FROM = 90
EMPTY_FIRE_AT = 105
SPIKE_AT = 120


def log(*a):
    print(*a, file=sys.stderr, flush=True)


class Player:
    def __init__(self):
        self.step = 0
        self.mirror = None
        self.spawned = False
        self.hits = 0
        self.empty_fired = False
        self.last = None
        self.fired = False

    def P(self, ct, xy):
        x, y = xy
        if self.mirror:
            x = ct.get_map_width() - 1 - x
        return Position(x, y)

    def D(self, c):
        if self.mirror:
            c = {"E": "W", "W": "E"}.get(c, c)
        return {"N": Direction.NORTH, "S": Direction.SOUTH, "E": Direction.EAST, "W": Direction.WEST}[c]

    def run(self, ct):
        try:
            self._run(ct)
        except Exception:
            log("R%d PROBER EXC %s" % (ct.get_current_round(), traceback.format_exc()))

    def _run(self, ct):
        r = ct.get_current_round()
        et = ct.get_entity_type()
        if self.mirror is None:
            if et == EntityType.CORE:
                self.mirror = ct.get_position().x < ct.get_map_width() // 2
            else:
                self.mirror = ct.get_position().x < ct.get_map_width() // 2
        if et == EntityType.CORE:
            if self.spawned:
                return
            me = ct.get_position()
            cands = [Position(me.x + dx, me.y + dy) for dx in range(-1, 3) for dy in range(-1, 3)]
            cands.sort(key=lambda p: (p.x if not self.mirror else -p.x))
            for p in cands:
                if ct.can_spawn(p):
                    ct.spawn_builder(p)
                    self.spawned = True
                    log("R%d PROBER core at %s team=%s spawned builder at %s" % (r, me, ct.get_team(), p))
                    return
            return
        if et == EntityType.SPIKE:
            self._spike(ct, r)
            return
        if et != EntityType.BUILDER_BOT:
            return
        if self.step >= len(PLAN):
            return
        s = PLAN[self.step]
        pos = ct.get_position()
        if s[0] == "goto":
            tgt = self.P(ct, s[1])
            if pos == tgt:
                self.step += 1
                s = PLAN[self.step]
            else:
                dx, dy = tgt.x - pos.x, tgt.y - pos.y
                d = None
                for ax in s[2]:
                    if ax == "x" and dx:
                        d = Direction.EAST if dx > 0 else Direction.WEST
                        break
                    if ax == "y" and dy:
                        d = Direction.SOUTH if dy > 0 else Direction.NORTH
                        break
                if d is not None and ct.can_move(d):
                    ct.move(d)
                return
        if s[0] == "spike":
            tp = pos.add(self.D(s[1]))
            if ct.can_build_spike(tp):
                sid = ct.build_spike(tp)
                log("R%d PROBER built spike id=%s at %s" % (r, sid, tp))
                self.step += 1
            return
        if s[0] == "probe":
            self._probe(ct, r)

    def _view(self, ct, p):
        bid = ct.get_tile_building_id(p)
        near = [e for e in ct.get_nearby_entities() if ct.get_position(e) == p]
        return "empty=%s barrier=%s fire=%s bid=%s pass=%s nearby_ids_on_tile=%s" % (
            ct.is_tile_empty(p), ct.can_build_barrier(p), ct.can_fire(p), bid, ct.is_tile_passable(p), near)

    def _probe(self, ct, r):
        t = self.P(ct, T)
        if r <= 140:
            parts = ["T@%d,%d[%s]" % (t.x, t.y, self._view(ct, t))]
            for n, xy in CTRL:
                p = self.P(ct, xy)
                parts.append("%s@%d,%d[%s]" % (n, p.x, p.y, self._view(ct, p)))
            st = " | ".join(parts)
            if st != self.last or r in (ATTACK_FROM - 1,):
                log("R%d PROBER pos=%s ti=%d %s" % (r, ct.get_position(), ct.get_global_resources(), st))
                self.last = st
        if r >= ATTACK_FROM and self.hits < 3:
            if ct.can_fire(t):
                ti0 = ct.get_global_resources()
                ct.fire(t)
                self.hits += 1
                log("R%d PROBER fired at T hit#%d ti %d->%d | after: T[%s]" % (
                    r, self.hits, ti0, ct.get_global_resources(), self._view(ct, t)))
            else:
                log("R%d PROBER can_fire(T) False, act=%s" % (r, ct.can_act()))
        if r >= EMPTY_FIRE_AT and not self.empty_fired:
            p = self.P(ct, CTRL[0][1])
            ti0 = ct.get_global_resources()
            cf = ct.can_fire(p)
            msg = "R%d PROBER empty-control fire test at %s can_fire=%s" % (r, p, cf)
            try:
                ct.fire(p)
                msg += " fire() ok ti %d->%d" % (ti0, ct.get_global_resources())
            except Exception as e:
                msg += " fire() raised %s: %s" % (type(e).__name__, e)
            log(msg)
            self.empty_fired = True

    def _spike(self, ct, r):
        if r > 160:
            return
        parts = []
        for c in RING:
            p = self.P(ct, c)
            parts.append("%d,%d:e=%s,f=%s,b=%s" % (p.x, p.y, ct.is_tile_empty(p), ct.can_fire(p), ct.get_tile_building_id(p)))
        st = " ".join(parts)
        if st != self.last:
            log("R%d PROBER spike-view %s" % (r, st))
            self.last = st
        if r >= SPIKE_AT and not self.fired:
            tgt = self.P(ct, (7, 1))
            if ct.can_fire(tgt):
                ct.fire(tgt)
                self.fired = True
                log("R%d PROBER spike FIRED at %s" % (r, tgt))
            else:
                log("R%d PROBER spike can_fire(%s) False" % (r, tgt))
