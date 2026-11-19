"""F1_pit_fire probe. Team A builds a Voltium harvester by its core, then a Sentinel (row 1) and a Gunner (row 2)
on the last column before the pit, both facing the pit. Team B puts Barriers on the first column past the pit
(rows 1 and 2) and walks away. The A turrets fire at any visible enemy building they can. Everything is logged
to stderr with the prefix 'PROBE'."""
import sys
from collections import deque
from fcode import Direction, EntityType, Environment, Position, Team

CARD = [Direction.NORTH, Direction.EAST, Direction.SOUTH, Direction.WEST]
ALL8 = [d for d in Direction if d != Direction.CENTRE]


def log(ct, *a):
    print("PROBE r%d %s %s id%d %s" % (ct.get_current_round(), ct.get_team().name, ct.get_entity_type().name,
                                        ct.get_id(), " ".join(str(x) for x in a)), file=sys.stderr)


def geometry(ct):
    axis, at, width = ct.get_pit()
    return axis, at, width, at - 1, at + width   # A front column, B front column


def bfs_step(ct, goal):
    me = ct.get_position()
    if me == goal:
        return None
    W, H = ct.get_map_width(), ct.get_map_height()
    prev = {me: None}
    q = deque([me])
    while q:
        p = q.popleft()
        if p == goal:
            break
        for d in CARD:
            n = p.add(d)
            if not (0 <= n.x < W and 0 <= n.y < H) or n in prev:
                continue
            if ct.is_in_vision(n) and not ct.is_tile_passable(n) and n != goal:
                continue
            if ct.get_tile_env(n) == Environment.VOID if ct.is_in_vision(n) else False:
                continue
            prev[n] = p
            q.append(n)
    if goal not in prev:
        return None
    p = goal
    while prev[p] != me:
        p = prev[p]
    for d in CARD:
        if me.add(d) == p:
            return d
    return None


class Player:
    def __init__(self):
        self.stage = 0
        self.last = None

    def run(self, ct):
        try:
            self._run(ct)
        except Exception as e:  # never die
            log(ct, "EXC", repr(e))

    def _run(self, ct):
        t = ct.get_entity_type()
        if t == EntityType.CORE:
            self.core(ct)
        elif t == EntityType.BUILDER_BOT:
            self.builder(ct)
        elif t in (EntityType.SENTINEL, EntityType.GUNNER):
            self.turret(ct)

    # ---------------- core
    def core(self, ct):
        r = ct.get_current_round()
        if r == 0:
            log(ct, "pos", ct.get_position(), "pit", ct.get_pit(), "pit_crossable", ct.pit_crossable(),
                "map", ct.get_map_width(), ct.get_map_height())
        v = ct.get_global_voltium()
        if v > 0 and ct.can_convert_ammo(v):
            ct.convert_ammo(v)
            log(ct, "convert", v, "ammo_now", ct.get_global_ammo())
        if self.stage == 0:
            volt = [p for p in ct.get_nearby_tiles() if ct.get_tile_env(p) == Environment.ORE_VOLTIUM]
            ref = volt[0] if volt else ct.get_position()
            cands = []
            for p in ct.get_nearby_tiles(8):
                if ct.can_spawn(p):
                    cands.append((p.distance_squared(ref), p))
            if cands:
                cands.sort()
                p = cands[0][1]
                ct.spawn_builder(p)
                log(ct, "spawn", p, "volt", volt)
                self.stage = 1
        if r % 50 == 0:
            log(ct, "ti", ct.get_global_resources(), "volt", ct.get_global_voltium(), "ammo", ct.get_global_ammo(),
                "hp", ct.get_hp())

    # ---------------- builder
    def builder(self, ct):
        axis, at, width, fa, fb = geometry(ct)
        if ct.get_team() == Team.A:
            plan = []
            if self.stage == 0:
                volt = [p for p in ct.get_nearby_tiles() if ct.get_tile_env(p) == Environment.ORE_VOLTIUM]
                if volt:
                    v = volt[0]
                    if ct.get_position().distance_squared(v) == 1:
                        if ct.can_build_harvester(v):
                            ct.build_harvester(v)
                            log(ct, "built HARVESTER", v)
                            self.stage = 1
                        return
                    goal = min((v.add(d) for d in CARD if ct.is_tile_passable(v.add(d))),
                               key=lambda p: p.distance_squared(ct.get_position()))
                    self.go(ct, goal)
                return
            jobs = {1: (Position(fa, 1), EntityType.SENTINEL), 2: (Position(fa, 2), EntityType.GUNNER)}
            if self.stage in jobs:
                tgt, kind = jobs[self.stage]
                stand = Position(fa - 1, tgt.y)
                if ct.get_position() != stand:
                    self.go(ct, stand)
                    return
                ok = ct.can_build(kind, tgt, Direction.EAST)
                if ok:
                    ct.build(kind, tgt, Direction.EAST)
                    log(ct, "built", kind.name, tgt, "facing EAST")
                    self.stage += 1
                elif ct.get_current_round() % 10 == 0:
                    log(ct, "cannot build yet", kind.name, tgt, "ti", ct.get_global_resources())
                return
            if self.stage == 3:
                self.go(ct, Position(1, 8))
        else:
            jobs = {0: Position(fb, 1), 1: Position(fb, 2)}
            if self.stage in jobs:
                tgt = jobs[self.stage]
                stand = Position(fb + 1, tgt.y)
                if ct.get_position() != stand:
                    self.go(ct, stand)
                    return
                if ct.can_build_barrier(tgt):
                    bid = ct.build_barrier(tgt)
                    log(ct, "built BARRIER", tgt, "id", bid)
                    self.stage += 1
                return
            self.go(ct, Position(ct.get_map_width() - 2, 8))

    def go(self, ct, goal):
        if ct.get_move_cooldown() > 0:
            return
        d = bfs_step(ct, goal)
        if d is not None and ct.can_move(d):
            ct.move(d)

    # ---------------- turrets
    def turret(self, ct):
        r = ct.get_current_round()
        me = ct.get_position()
        att = ct.get_attackable_tiles()
        enemy = []
        for bid in ct.get_nearby_buildings():
            if ct.get_team(bid) != ct.get_team():
                enemy.append((bid, ct.get_entity_type(bid).name, ct.get_position(bid), ct.get_hp(bid)))
        if self.stage == 0:
            log(ct, "pos", me, "facing", ct.get_direction(), "vision_r2", ct.get_vision_radius_sq(),
                "attackable", sorted((p.x, p.y) for p in att))
            self.stage = 1
        tgts = []
        for bid, name, pos, hp in enemy:
            tgts.append((pos, bid, name, hp, pos in att, ct.can_fire(pos), ct.pit_separates(me, pos),
                         me.distance_squared(pos)))
        state = (tuple(tgts), ct.get_global_ammo() >= 10)
        fired = None
        for pos, bid, name, hp, inatt, cf, sep, d2 in tgts:
            if cf:
                ct.fire(pos)
                fired = (pos, bid, name, hp)
                break
        if fired or state != self.last or r % 100 == 0:
            log(ct, "ammo", ct.get_global_ammo(), "enemy_bldgs[pos,id,type,hp,in_attackable,can_fire,pit_separates,d2]",
                tgts, "FIRED" if fired else "nofire", fired or "")
        self.last = state
