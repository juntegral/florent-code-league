"""F4 friendly-fire probe, variant 2: the own target buildings are CONVEYORS (facing local NORTH) instead of barriers.
Original doc follows.
F4 friendly-fire probe. Scripted layout (local coords; the right-hand team is mirrored in x):
  harvester on voltium (3,1) feeding the core; Gunner at (3,5) facing local EAST with an OWN barrier at (5,5);
  Sentinel at (3,7) facing local EAST with an OWN barrier at (6,7).
Each turret logs the own barrier's HP every round and fires at the barrier tile (at most MAX_SHOTS times),
calling fire() even when can_fire() is False (exception caught and logged). All output goes to stderr."""
import sys

from fcode import Direction, EntityType, Position

W = 20
MAX_SHOTS = 3


def log(ct, side, msg):
    print("F4 r=%d side=%s id=%d %s" % (ct.get_current_round(), side, ct.get_id(), msg), file=sys.stderr)


def side_of(ct):
    return "L" if ct.get_position().x < W // 2 else "R"


def mp(side, lx, ly):
    return Position(lx, ly) if side == "L" else Position(W - 1 - lx, ly)


def md(side, d):
    if side == "L":
        return d
    return {Direction.EAST: Direction.WEST, Direction.WEST: Direction.EAST}.get(d, d)


E, Wd, N, S = Direction.EAST, Direction.WEST, Direction.NORTH, Direction.SOUTH
# (kind, arg...) steps in local coordinates
STEPS = [
    ("harv", 3, 1),
    ("move", S), ("move", S),
    ("gunner", 3, 5, E),
    ("move", E), ("move", E),
    ("barrier", 5, 5),
    ("move", Wd), ("move", S), ("move", S), ("move", S),
    ("sentinel", 3, 7, E),
    ("move", S), ("move", E), ("move", E),
    ("barrier", 6, 7),
    ("move", E), ("move", S),
]


class Player:
    def __init__(self):
        self.side = None
        self.step = 0
        self.spawned = False
        self.shots = 0
        self.tried_illegal = False
        self.pending = None  # (target, barrier_id, hp_before)

    def run(self, ct):
        try:
            if self.side is None:
                self.side = side_of(ct)
            t = ct.get_entity_type()
            if t == EntityType.CORE:
                self.core(ct)
            elif t == EntityType.BUILDER_BOT:
                self.builder(ct)
            elif t in (EntityType.GUNNER, EntityType.SENTINEL):
                self.turret(ct, t)
        except Exception as e:  # never die
            log(ct, self.side, "EXC %r" % (e,))

    def core(self, ct):
        r = ct.get_current_round()
        if not self.spawned:
            p = mp(self.side, 3, 2)
            if ct.can_spawn(p):
                ct.spawn_builder(p)
                self.spawned = True
                log(ct, self.side, "spawned builder at %s" % (p,))
        v = ct.get_global_voltium()
        if v > 0 and ct.can_convert_ammo(v):
            ct.convert_ammo(v)
        if r % 10 == 0:
            log(ct, self.side, "core volt=%d ammo=%d ti=%d" % (ct.get_global_voltium(), ct.get_global_ammo(), ct.get_global_resources()))
        if r >= 150 and self.side == "L":
            log(ct, self.side, "resign to end game")
            ct.resign("probe done")

    def builder(self, ct):
        if self.step >= len(STEPS):
            return
        s = STEPS[self.step]
        k = s[0]
        ok = False
        if k == "move":
            d = md(self.side, s[1])
            if ct.can_move(d):
                ct.move(d)
                ok = True
        elif k == "harv":
            p = mp(self.side, s[1], s[2])
            if ct.can_build_harvester(p):
                ct.build_harvester(p)
                ok = True
        elif k == "barrier":
            p = mp(self.side, s[1], s[2])
            if ct.can_build_conveyor(p, Direction.NORTH):
                bid = ct.build_conveyor(p, Direction.NORTH)
                ok = True
                log(ct, self.side, "built own CONVEYOR id=%s at %s hp=%d" % (bid, p, ct.get_hp(bid)))
        elif k in ("gunner", "sentinel"):
            p = mp(self.side, s[1], s[2])
            d = md(self.side, s[3])
            if k == "gunner" and ct.can_build_gunner(p, d):
                bid = ct.build_gunner(p, d)
                ok = True
            elif k == "sentinel" and ct.can_build_sentinel(p, d):
                bid = ct.build_sentinel(p, d)
                ok = True
            if ok:
                log(ct, self.side, "built %s id=%s at %s facing %s" % (k.upper(), bid, p, d))
        if ok:
            self.step += 1
            if self.step == len(STEPS):
                log(ct, self.side, "builder done at %s" % (ct.get_position(),))

    def own_barrier_in_line(self, ct):
        me = ct.get_position()
        d = ct.get_direction()
        my_team = ct.get_team()
        p = me
        for _ in range(6):
            p = p.add(d)
            if not (0 <= p.x < W and 0 <= p.y < ct.get_map_height()):
                return None, None
            bid = ct.get_tile_building_id(p)
            if bid is not None and ct.get_entity_type(bid) == EntityType.CONVEYOR and ct.get_team(bid) == my_team:
                return p, bid
        return None, None

    def turret(self, ct, t):
        name = "GUNNER" if t == EntityType.GUNNER else "SENTINEL"
        cost = 4 if t == EntityType.GUNNER else 10
        tgt, bid = self.own_barrier_in_line(ct)
        if self.pending is not None:
            ptgt, pbid, hp0 = self.pending
            alive = ct.get_tile_building_id(ptgt) == pbid
            hp1 = ct.get_hp(pbid) if alive else None
            log(ct, self.side, "%s AFTER-SHOT barrier id=%d hp_before=%d hp_now=%s alive=%s" % (name, pbid, hp0, hp1, alive))
            self.pending = None
        if tgt is None:
            return
        hp = ct.get_hp(bid)
        cf = ct.can_fire(tgt)
        gt = ct.get_gunner_target() if t == EntityType.GUNNER else "n/a"
        team_ok = ct.get_team(bid) == ct.get_team()
        # bots between turret and barrier would confuse the ray; check
        me = ct.get_position()
        d = ct.get_direction()
        p = me.add(d)
        clear = True
        while p != tgt:
            if ct.get_tile_builder_bot_id(p) is not None:
                clear = False
            p = p.add(d)
        log(ct, self.side, "%s at %s facing %s own_barrier id=%d at %s same_team=%s hp=%d ammo=%d cd=%d can_fire=%s gunner_target=%s clear=%s"
            % (name, me, d, bid, tgt, team_ok, hp, ct.get_global_ammo(), ct.get_action_cooldown(), cf, gt, clear))
        if self.shots >= MAX_SHOTS or not clear:
            return
        if ct.get_global_ammo() < cost or ct.get_action_cooldown() > 0:
            return
        if not cf and self.tried_illegal:
            return
        a0 = ct.get_global_ammo()
        try:
            ct.fire(tgt)
            self.shots += 1
            log(ct, self.side, "%s FIRED at own barrier %s (can_fire was %s) ammo %d->%d hp_immediately=%d"
                % (name, tgt, cf, a0, ct.get_global_ammo(), ct.get_hp(bid) if ct.get_tile_building_id(tgt) == bid else -1))
            self.pending = (tgt, bid, hp)
        except Exception as e:
            self.tried_illegal = True
            log(ct, self.side, "%s fire() RAISED %r (can_fire was %s)" % (name, e, cf))
