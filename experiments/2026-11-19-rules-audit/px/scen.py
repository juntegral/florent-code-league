"""Scenario tables for the rule probe bot."""
from fcode import Direction, EntityType, Environment, Position, Team

import main as M
from main import ALL8, CARD, E, N, P, S, W, call, cds, log, tile, tname

CORE, SPAWN, BOT, TURRET = {}, {}, {}, {}


def say(text):
    def f(ct, me):
        log(ct, me, text)
        return "next"
    return f


def build(kind, pos, d=None, end=True):
    """Build when legal (retry every round); logs cost, balance, scale."""
    def f(ct, me):
        can = getattr(ct, "can_build_" + kind)
        args = (pos,) if d is None else (pos, d)
        if not can(*args):
            if ct.get_current_round() % 10 == 0:
                log(ct, me, "waiting to build %s at (%d,%d): %s Ti=%d %s" % (kind, pos.x, pos.y, tile(ct, pos), ct.get_global_resources(), cds(ct)))
            return "stay"
        cost = getattr(ct, "get_%s_cost" % kind)()
        ti = ct.get_global_resources()
        rid = getattr(ct, "build_" + kind)(*args)
        log(ct, me, "built %s at (%d,%d)%s returned=%s cost=%d Ti %d->%d scale=%s units=%d %s" % (
            kind, pos.x, pos.y, "" if d is None else " facing " + d.value, rid, cost, ti, ct.get_global_resources(),
            ct.get_scale_percent(), ct.get_unit_count(), cds(ct)))
        return "end" if end else "next"
    return f


# ---------------------------------------------------------------- g1: economy geometry
def g1_core(ct, me):
    r = ct.get_current_round()
    if r == 0:
        pos = ct.get_position()
        Wd, Hd = ct.get_map_width(), ct.get_map_height()
        log(ct, me, "pos=(%d,%d) hp=%d/%d Ti=%d volt=%d ammo=%d scale=%s units=%d vision_r2=%d map=%dx%d pit=%s" % (
            pos.x, pos.y, ct.get_hp(), ct.get_max_hp(), ct.get_global_resources(), ct.get_global_voltium(), ct.get_global_ammo(),
            ct.get_scale_percent(), ct.get_unit_count(), ct.get_vision_radius_sq(), Wd, Hd, ct.get_pit()))
        vis = ct.get_nearby_tiles()
        xs = [p.x for p in vis]
        ys = [p.y for p in vis]
        log(ct, me, "vision tiles n=%d x %d..%d y %d..%d max_d2_from_pos=%d" % (len(vis), min(xs), max(xs), min(ys), max(ys),
                                                                              max(pos.distance_squared(p) for p in vis)))
        for d2 in (2, 8):
            t = call(ct, me, "get_nearby_tiles", d2)
            if t is not None:
                log(ct, me, "nearby_tiles(%d) = %s" % (d2, sorted((p.x, p.y) for p in t)))
        sp = sorted((p.x, p.y) for p in vis if ct.can_spawn(p))
        log(ct, me, "can_spawn tiles n=%d: %s" % (len(sp), sp))
        log(ct, me, "own footprint: " + " | ".join(tile(ct, P(pos.x + dx, pos.y + dy)) for dx in (-1, 0, 1, 2) for dy in (-1, 0, 1, 2)
                                                  if ct.get_tile_building_id(P(pos.x + dx, pos.y + dy)) is not None))
        log(ct, me, "costs bot=%d harv=%d conv=%d split=%d barr=%d gun=%d sent=%d launch=%d spike=%d mine=%d" % (
            ct.get_builder_bot_cost(), ct.get_harvester_cost(), ct.get_conveyor_cost(), ct.get_splitter_cost(), ct.get_barrier_cost(),
            ct.get_gunner_cost(), ct.get_sentinel_cost(), ct.get_launcher_cost(), ct.get_spike_cost(), ct.get_mine_cost()))
    ti = ct.get_global_resources()
    last = me.mem.get("ti")
    if last is not None and ti != last and r < 70:
        log(ct, me, "Ti %d -> %d (%+d)" % (last, ti, ti - last))
    me.mem["ti"] = ti
    if r in (200, 999):
        log(ct, me, "Ti=%d units=%d scale=%s" % (ti, ct.get_unit_count(), ct.get_scale_percent()))


def g1_core_passable(ct, me):
    for d in CARD:
        q = ct.get_position().add(d)
        log(ct, me, "at (%d,%d) dir %s: %s can_move=%s is_tile_passable=%s is_tile_empty=%s" % (
            ct.get_position().x, ct.get_position().y, d.value, tile(ct, q), ct.can_move(d), ct.is_tile_passable(q), ct.is_tile_empty(q)))
    return "end"


def watch_conv(pos, until):
    def f(ct, me):
        b = ct.get_tile_building_id(pos)
        log(ct, me, "conveyor (%d,%d) stored=%s Ti=%d" % (pos.x, pos.y, ct.get_stored_resource(b) if b is not None else "gone", ct.get_global_resources()))
        return "stay" if ct.get_current_round() < until else "end"
    return f


def g1_ore_builds(pos):
    def f(ct, me):
        log(ct, me, "on ore %s: conveyor=%s splitter=%s barrier=%s mine=%s gunner=%s sentinel=%s launcher=%s spike=%s harvester=%s" % (
            tile(ct, pos), ct.can_build_conveyor(pos, N), ct.can_build_splitter(pos, N), ct.can_build_barrier(pos), ct.can_build_mine(pos),
            ct.can_build_gunner(pos, N), ct.can_build_sentinel(pos, N), ct.can_build_launcher(pos), ct.can_build_spike(pos),
            ct.can_build_harvester(pos)))
        return "end"
    return f


CORE["g1"] = g1_core
SPAWN[("g1", "A")] = [(0, P(4, 3)), (1, P(4, 5))]
SPAWN[("g1", "B")] = [(0, P(11, 6)), (1, P(11, 4))]
BOT[("g1", "A", 0)] = [("do", build("harvester", P(4, 4))), ("go", P(3, 3)), ("do", g1_core_passable)]
BOT[("g1", "A", 1)] = [("go", P(7, 2)), ("do", build("harvester", P(7, 1))), ("go", P(6, 2)), ("do", say("arrived next to conveyor site")),
                       ("do", build("conveyor", P(6, 1), W)), ("do", watch_conv(P(6, 1), 40))]
# B: harvester on the ore DIAGONAL to its core (11,3); B1 asks what can be built on an ore tile (8,8)
BOT[("g1", "B", 0)] = [("go", P(11, 2)), ("do", build("harvester", P(11, 3)))]
BOT[("g1", "B", 1)] = [("go", P(8, 7)), ("do", g1_ore_builds(P(8, 8)))]


# ---------------------------------------------------------------- g2: builder rules
def g2_vision(ct, me):
    pos = ct.get_position()
    vis = ct.get_nearby_tiles()
    Wd, Hd = ct.get_map_width(), ct.get_map_height()
    geo = sum(1 for x in range(Wd) for y in range(Hd) if (x - pos.x) ** 2 + (y - pos.y) ** 2 <= 20)
    log(ct, me, "vision at (%d,%d): get_nearby_tiles n=%d, in-bounds tiles with d2<=20 n=%d" % (pos.x, pos.y, len(vis), geo))
    for q in (P(7, 1), P(8, 1), P(9, 1), P(10, 1), P(8, 0)):
        log(ct, me, "behind wall: is_in_vision(%d,%d)=%s %s" % (q.x, q.y, ct.is_in_vision(q), tile(ct, q)))
    return "end"


def builds_at(pos, tag):
    def f(ct, me):
        log(ct, me, "%s %s: can_build conveyor=%s barrier=%s mine=%s gunner=%s spike=%s launcher=%s harvester=%s | can_fire=%s can_heal=%s can_destroy=%s" % (
            tag, tile(ct, pos), ct.can_build_conveyor(pos, N), ct.can_build_barrier(pos), ct.can_build_mine(pos), ct.can_build_gunner(pos, N),
            ct.can_build_spike(pos), ct.can_build_launcher(pos), ct.can_build_harvester(pos), ct.can_fire(pos), ct.can_heal(pos), ct.can_destroy(pos)))
        return "end"
    return f


def attack(pos, tag):
    def f(ct, me):
        before = tile(ct, pos)
        ti = ct.get_global_resources()
        ok = ct.can_fire(pos)
        if ok:
            ct.fire(pos)
        log(ct, me, "%s attack: before %s | can_fire=%s | after %s | Ti %d->%d %s" % (tag, before, ok, tile(ct, pos), ti, ct.get_global_resources(), cds(ct)))
        return "end"
    return f


def g2_move_then_act(ct, me):
    log(ct, me, "before move: %s can_move(E)=%s can_build_barrier(S)=%s" % (cds(ct), ct.can_move(E), ct.can_build_barrier(ct.get_position().add(S))))
    ct.move(E)
    s = ct.get_position().add(S)
    log(ct, me, "after move to (%d,%d): %s can_move(N)=%s can_build_barrier(S)=%s can_build_conveyor(S)=%s" % (
        ct.get_position().x, ct.get_position().y, cds(ct), ct.can_move(N), ct.can_build_barrier(s), ct.can_build_conveyor(s, N)))
    call(ct, me, "build_barrier", s)
    return "end"


def g2_act_then_move(ct, me):
    s = ct.get_position().add(S)
    log(ct, me, "next round before build: %s can_move(N)=%s can_build_barrier(S)=%s" % (cds(ct), ct.can_move(N), ct.can_build_barrier(s)))
    ct.build_barrier(s)
    log(ct, me, "after build: %s can_move(N)=%s can_move(W)=%s can_destroy(S)=%s" % (cds(ct), ct.can_move(N), ct.can_move(W), ct.can_destroy(s)))
    call(ct, me, "move", W)
    ti = ct.get_global_resources()
    call(ct, me, "destroy", s)
    log(ct, me, "after destroy of own barrier: Ti %d->%d scale=%s %s can_move(N)=%s" % (ti, ct.get_global_resources(), ct.get_scale_percent(), cds(ct), ct.can_move(N)))
    return "end"


def g2_refund(pos):
    def f(ct, me):
        b = ct.get_tile_building_id(pos)
        st = ct.get_stored_resource(b)
        if st is None:
            return "stay"
        ti = ct.get_global_resources()
        sc = ct.get_scale_percent()
        ct.destroy(pos)
        log(ct, me, "destroyed own conveyor (%d,%d) holding %s: Ti %d->%d scale %s->%s" % (pos.x, pos.y, st, ti, ct.get_global_resources(), sc, ct.get_scale_percent()))
        return "end"
    return f


def g2_own_mine(ct, me):
    s = ct.get_position().add(S)
    log(ct, me, "own mine tile %s can_move(S)=%s is_tile_passable=%s is_tile_empty=%s" % (tile(ct, s), ct.can_move(S), ct.is_tile_passable(s), ct.is_tile_empty(s)))
    if ct.can_move(S):
        ct.move(S)
        log(ct, me, "moved onto own mine: hp=%d here %s" % (ct.get_hp(), tile(ct, ct.get_position())))
    return "end"


def g2_core(ct, me):
    r = ct.get_current_round()
    if r in (0, 100):
        log(ct, me, "Ti=%d scale=%s units=%d" % (ct.get_global_resources(), ct.get_scale_percent(), ct.get_unit_count()))


CORE["g2"] = g2_core
SPAWN[("g2", "A")] = [(0, P(4, 3)), (1, P(4, 5)), (2, P(4, 6))]
SPAWN[("g2", "B")] = [(0, P(11, 4))]
BOT[("g2", "A", 0)] = [("go", P(6, 1)), ("do", g2_vision), ("go", P(7, 5)), ("wait", 18), ("do", builds_at(P(8, 5), "enemy-bot tile")),
                       ("wait", 22), ("do", attack(P(8, 5), "enemy bot alone")), ("wait", 34), ("go", P(7, 4)), ("wait", 36),
                       ("do", attack(P(8, 4), "enemy bot on enemy conveyor #1")), ("do", attack(P(8, 4), "enemy bot on enemy conveyor #2")),
                       ("do", build("barrier", P(6, 4))), ("do", builds_at(P(6, 4), "own barrier tile")), ("do", attack(P(6, 4), "own barrier"))]
BOT[("g2", "B", 0)] = [("go", P(8, 5)), ("wait", 28), ("do", build("conveyor", P(8, 4), N)), ("go", P(8, 4)),
                       ("do", say("standing on own conveyor at (8,4)"))]
BOT[("g2", "A", 1)] = [("go", P(4, 7)), ("go", P(2, 7)), ("do", build("harvester", P(2, 8))), ("go", P(1, 7)), ("do", build("conveyor", P(1, 8), S)),
                       ("do", g2_refund(P(1, 8))), ("go", P(1, 6)), ("go", P(4, 6)), ("go", P(4, 7)), ("do", build("mine", P(4, 8))), ("do", g2_own_mine),
                       ("do", say("next round on own mine, still alive"))]
BOT[("g2", "A", 2)] = [("go", P(6, 6)), ("wait", 12), ("do", g2_move_then_act), ("do", g2_act_then_move), ("wait", 16),
                       ("do", builds_at(P(7, 5), "own-bot tile")), ("do", build("conveyor", P(7, 5), N)),
                       ("do", say("conveyor built under own bot"))]


# ---------------------------------------------------------------- g3: ammo, gunner, sentinel
def g3_core(ct, me):
    r = ct.get_current_round()
    v = ct.get_global_voltium()
    am = ct.get_global_ammo()
    if v > 0:
        ok = ct.can_convert_ammo(v)
        if ok:
            ct.convert_ammo(v)
        n = me.mem.get("conv", 0)
        if n < 4:
            log(ct, me, "voltium=%d ammo=%d can_convert(all)=%s -> voltium=%d ammo=%d %s | second convert same round: can_convert(1)=%s" % (
                v, am, ok, ct.get_global_voltium(), ct.get_global_ammo(), cds(ct), ct.can_convert_ammo(1)))
        me.mem["conv"] = n + 1
    if r % 250 == 0:
        log(ct, me, "Ti=%d voltium=%d ammo=%d hp=%d" % (ct.get_global_resources(), ct.get_global_voltium(), ct.get_global_ammo(), ct.get_hp()))


def line(ct, tiles):
    return " | ".join(tile(ct, t) for t in tiles)


def patterns(ct, me):
    pos = ct.get_position()
    for et in (EntityType.GUNNER, EntityType.SENTINEL):
        for d in ALL8:
            t = ct.get_attackable_tiles_from(pos, d, et)
            log(ct, me, "pattern %s facing %s from (%d,%d): n=%d %s" % (et.value, d.value, pos.x, pos.y, len(t), [(p.x - pos.x, p.y - pos.y) for p in t]))
    for et in (EntityType.LAUNCHER, EntityType.SPIKE):
        t = ct.get_attackable_tiles_from(pos, N, et)
        log(ct, me, "pattern %s from (%d,%d): n=%d max_d2=%d" % (et.value, pos.x, pos.y, len(t), max(pos.distance_squared(p) for p in t)))


def g3_sentinel(ct, me):
    r = ct.get_current_round()
    T = [P(7, 1), P(8, 1), P(9, 1), P(10, 1), P(11, 1)]
    if "init" not in me.mem:
        me.mem["init"] = 1
        me.idx = "S"
        log(ct, me, "first run pos=%s dir=%s vision_r2=%d attackable=%s" % (tuple(ct.get_position()), ct.get_direction().value, ct.get_vision_radius_sq(),
                                                                          sorted((p.x, p.y) for p in ct.get_attackable_tiles())))
        patterns(ct, me)
    cf = [ct.can_fire(t) for t in T]
    key = (tuple(cf), ct.get_global_ammo() >= 10)
    if me.mem.get("key") != key:
        me.mem["key"] = key
        log(ct, me, "can_fire per tile (7..11,1)=%s ammo=%d %s | %s" % (cf, ct.get_global_ammo(), cds(ct), line(ct, T)))
    if r < 60:
        tgt = P(9, 1)
    elif r < 100:
        tgt = P(10, 1)
    elif r < 110:
        tgt = P(8, 1)      # an empty tile on the line
    else:
        tgt = P(7, 1)      # own barrier
    shots = me.mem.get("shots", 0)
    if shots < 12 and ct.can_fire(tgt):
        before = line(ct, T)
        am = ct.get_global_ammo()
        ct.fire(tgt)
        me.mem["shots"] = shots + 1
        log(ct, me, "FIRED at (%d,%d): ammo %d->%d %s\n      before %s\n      after  %s" % (tgt.x, tgt.y, am, ct.get_global_ammo(), cds(ct), before, line(ct, T)))


def g3_gunner(ct, me):
    r = ct.get_current_round()
    T = [P(7, 8), P(8, 8), P(9, 8)]
    if "init" not in me.mem:
        me.mem["init"] = 1
        me.idx = "G"
        log(ct, me, "first run pos=%s dir=%s vision_r2=%d attackable=%s" % (tuple(ct.get_position()), ct.get_direction().value, ct.get_vision_radius_sq(),
                                                                          sorted((p.x, p.y) for p in ct.get_attackable_tiles())))
    tg = ct.get_gunner_target()
    cf = [ct.can_fire(t) for t in T]
    key = (tg, tuple(cf))
    if me.mem.get("key") != key:
        me.mem["key"] = key
        log(ct, me, "gunner_target=%s can_fire per tile (7..9,8)=%s ammo=%d %s | %s" % (tg, cf, ct.get_global_ammo(), cds(ct), line(ct, T)))
    if r == 130:
        ti = ct.get_global_resources()
        log(ct, me, "rotate: can_rotate(N)=%s can_rotate(E same)=%s can_rotate(NE)=%s %s" % (ct.can_rotate(N), ct.can_rotate(E), ct.can_rotate(Direction.NORTHEAST), cds(ct)))
        call(ct, me, "rotate", Direction.NORTHEAST)
        log(ct, me, "after rotate: dir=%s Ti %d->%d %s attackable=%s" % (ct.get_direction().value, ti, ct.get_global_resources(), cds(ct),
                                                                       sorted((p.x, p.y) for p in ct.get_attackable_tiles())))
        return
    if r < 50 or (52 <= r < 75) or r > 125:
        return
    shots = me.mem.get("shots", 0)
    if tg is not None and shots < 14 and ct.can_fire(tg):
        before = line(ct, T)
        am = ct.get_global_ammo()
        ct.fire(tg)
        me.mem["shots"] = shots + 1
        log(ct, me, "FIRED at (%d,%d): ammo %d->%d %s\n      before %s\n      after  %s" % (tg.x, tg.y, am, ct.get_global_ammo(), cds(ct), before, line(ct, T)))


def destroy_at(pos):
    def f(ct, me):
        call(ct, me, "destroy", pos)
        return "end"
    return f


def hp_watch(until):
    def f(ct, me):
        hp = ct.get_hp()
        if me.mem.get("hp") != hp:
            log(ct, me, "my hp %s -> %d at %s" % (me.mem.get("hp"), hp, tuple(ct.get_position())))
            me.mem["hp"] = hp
        return "stay" if ct.get_current_round() < until else "end"
    return f


CORE["g3"] = g3_core
TURRET[("g3", "A", "sentinel")] = g3_sentinel
TURRET[("g3", "A", "gunner")] = g3_gunner
SPAWN[("g3", "A")] = [(0, P(4, 3)), (1, P(4, 5)), (2, P(4, 6))]
SPAWN[("g3", "B")] = [(0, P(11, 4)), (1, P(11, 6))]
BOT[("g3", "A", 0)] = [("go", P(5, 3)), ("do", build("harvester", P(5, 4))), ("go", P(4, 3)), ("do", build("conveyor", P(4, 4), W)), ("go", P(1, 3))]
BOT[("g3", "A", 1)] = [("go", P(4, 2)), ("go", P(7, 2)), ("do", build("barrier", P(7, 1))), ("go", P(6, 2)), ("do", build("sentinel", P(6, 1), E))]
BOT[("g3", "A", 2)] = [("go", P(7, 7)), ("do", build("conveyor", P(7, 8), E)), ("go", P(6, 7)), ("do", build("gunner", P(6, 8), E)),
                       ("wait", 68), ("go", P(7, 7)), ("do", destroy_at(P(7, 8)))]
BOT[("g3", "B", 0)] = [("go", P(10, 1)), ("do", build("barrier", P(9, 1))), ("do", hp_watch(400))]
BOT[("g3", "B", 1)] = [("go", P(9, 8)), ("do", build("barrier", P(8, 8))), ("do", hp_watch(400))]


# ---------------------------------------------------------------- g4: launcher, spike, mine
def g4_launcher(ct, me):
    r = ct.get_current_round()
    pos = ct.get_position()
    if "init" not in me.mem:
        me.mem["init"] = 1
        me.idx = "L"
        at = ct.get_attackable_tiles()
        log(ct, me, "first run pos=%s vision_r2=%d attackable n=%d max_d2=%d %s" % (tuple(pos), ct.get_vision_radius_sq(), len(at),
                                                                                  max(pos.distance_squared(p) for p in at), cds(ct)))
    if r == 15:
        src = P(5, 3)
        for tgt, why in ((P(11, 3), "d2=25 diagonal to enemy core"), (P(11, 4), "d2=26 orthogonal to enemy core"), (P(11, 5), "d2=29 out of range"),
                         (P(12, 4), "enemy core tile"), (P(8, 1), "own conveyor"), (P(9, 2), "own barrier"), (P(8, 2), "own bot standing"),
                         (P(5, 2), "own mine"), (P(5, 4), "own spike"), (P(6, 3), "launcher itself"), (P(5, 3), "the bot's own tile"),
                         (P(7, 3), "empty adjacent"), (P(7, 4), "enemy bot standing")):
            log(ct, me, "can_launch(own bot (5,3) -> (%d,%d) %s) = %s | %s" % (tgt.x, tgt.y, why, ct.can_launch(src, tgt), tile(ct, tgt)))
        log(ct, me, "pit_crossable=%s pit=%s" % (ct.pit_crossable(), ct.get_pit()))
        call(ct, me, "can_fire", P(7, 3))
        call(ct, me, "can_launch", P(8, 2), P(7, 3))
    if r == 20:
        log(ct, me, "before launch: %s %s" % (cds(ct), tile(ct, P(5, 3))))
        call(ct, me, "launch", P(5, 3), P(11, 4))
        log(ct, me, "after launch: %s | src %s | dst %s | can_launch again same round (7,4)->(7,3)=%s" % (
            cds(ct), tile(ct, P(5, 3)), tile(ct, P(11, 4)), ct.can_launch(P(7, 4), P(7, 3))))
    if r == 21:
        log(ct, me, "round after launch: %s" % cds(ct))
    if r == 30:
        log(ct, me, "launching the later-spawned bot: %s" % tile(ct, P(5, 3)))
        call(ct, me, "launch", P(5, 3), P(10, 3))
    if r == 40:
        e = P(7, 4)
        log(ct, me, "enemy bot %s: can_launch -> own mine (5,2)=%s, -> (7,3)=%s" % (tile(ct, e), ct.can_launch(e, P(5, 2)), ct.can_launch(e, P(7, 3))))
        call(ct, me, "launch", e, P(5, 2))
        log(ct, me, "after throwing the enemy bot onto own mine: src %s | mine tile %s" % (tile(ct, e), tile(ct, P(5, 2))))


def g4_spike(ct, me):
    pos = ct.get_position()
    if "init" not in me.mem:
        me.mem["init"] = 1
        me.idx = "K"
        log(ct, me, "first run pos=%s vision_r2=%d attackable=%s %s" % (tuple(pos), ct.get_vision_radius_sq(),
                                                                       sorted((p.x, p.y) for p in ct.get_attackable_tiles()), cds(ct)))
    en = []
    for t in ct.get_attackable_tiles():
        for o in (ct.get_tile_builder_bot_id(t), ct.get_tile_building_id(t)):
            if o is not None and ct.get_team(o) != ct.get_team():
                en.append(t)
                break
    if en and ct.can_fire(en[0]) and me.mem.get("shots", 0) < 8:
        before = line(ct, en)
        ct.fire(en[0])
        me.mem["shots"] = me.mem.get("shots", 0) + 1
        log(ct, me, "FIRED: %s\n      before %s\n      after  %s" % (cds(ct), before, line(ct, en)))


def g4_thrown(ct, me):
    r = ct.get_current_round()
    pos = ct.get_position()
    if me.mem.get("pos") != pos or 19 <= r <= 22 or 29 <= r <= 32:
        log(ct, me, "pos=%s hp=%d %s can_move N/E/S/W=%s" % (tuple(pos), ct.get_hp(), cds(ct), [ct.can_move(d) for d in CARD]))
        me.mem["pos"] = pos
    for d in CARD:
        q = pos.add(d)
        if 0 <= q.x < ct.get_map_width() and 0 <= q.y < ct.get_map_height() and me.mem.get("hits", 0) < 3:
            b = ct.get_tile_building_id(q)
            if b is not None and ct.get_team(b) != ct.get_team() and ct.can_fire(q):
                hp = ct.get_hp(b)
                ct.fire(q)
                me.mem["hits"] = me.mem.get("hits", 0) + 1
                log(ct, me, "hit enemy %s at (%d,%d): hp %d->%d" % (ct.get_entity_type(b).value, q.x, q.y, hp, ct.get_hp(b)))
                break
    return "stay" if r < 60 else "end"


def g4_core(ct, me):
    r = ct.get_current_round()
    hp = ct.get_hp()
    if me.mem.get("hp", 500) != hp:
        log(ct, me, "core hp %d -> %d" % (me.mem.get("hp", 500), hp))
    me.mem["hp"] = hp
    if r in (0, 100):
        log(ct, me, "Ti=%d scale=%s units=%d" % (ct.get_global_resources(), ct.get_scale_percent(), ct.get_unit_count()))


CORE["g4"] = g4_core
TURRET[("g4", "A", "launcher")] = g4_launcher
TURRET[("g4", "A", "spike")] = g4_spike
SPAWN[("g4", "A")] = [(0, P(4, 3)), (1, P(4, 5)), (22, P(4, 3))]
SPAWN[("g4", "B")] = [(0, P(11, 4)), (1, P(11, 6))]
BOT[("g4", "A", 0)] = [("go", P(5, 3)), ("do", build("launcher", P(6, 3))), ("do", build("mine", P(5, 2))), ("do", build("spike", P(5, 4))),
                       ("do", g4_thrown)]
BOT[("g4", "A", 1)] = [("go", P(8, 5)), ("go", P(8, 2)), ("do", build("conveyor", P(8, 1), E)), ("do", build("barrier", P(9, 2)))]
BOT[("g4", "A", 2)] = [("go", P(5, 3)), ("do", g4_thrown)]
BOT[("g4", "B", 0)] = [("go", P(7, 4)), ("do", hp_watch(400))]
BOT[("g4", "B", 1)] = [("go", P(5, 6)), ("go", P(5, 5)), ("do", hp_watch(400))]


# ---------------------------------------------------------------- g5: economy mode and pits
def pitw(ct):
    p = ct.get_pit()
    return 0 if p is None else p[2]


def g5_launcher(ct, me):
    r = ct.get_current_round()
    w = pitw(ct)
    tx = 8 + w + (0 if w else 2)
    if "init" not in me.mem:
        me.mem["init"] = 1
        me.idx = "L"
        log(ct, me, "first run pos=%s map=%dx%d pit=%s pit_crossable=%s" % (tuple(ct.get_position()), ct.get_map_width(), ct.get_map_height(), ct.get_pit(), ct.pit_crossable()))
    if r == 15:
        for x in range(7, min(13, ct.get_map_width())):
            t = P(x, 3)
            log(ct, me, "can_launch((5,3)->(%d,3)) = %s d2=%d pit_separates(launcher,target)=%s | %s" % (
                x, ct.can_launch(P(5, 3), t), ct.get_position().distance_squared(t), ct.pit_separates(ct.get_position(), t), tile(ct, t)))
    if r == 20:
        t = P(tx, 3)
        log(ct, me, "launching own bot to (%d,3): units before=%d" % (tx, ct.get_unit_count()))
        call(ct, me, "launch", P(5, 3), t)
        log(ct, me, "after: units=%d dst %s" % (ct.get_unit_count(), tile(ct, t)))
    if r == 22:
        log(ct, me, "units two rounds later=%d" % ct.get_unit_count())


def g5_after(ct, me):
    r = ct.get_current_round()
    if r < 21:
        return "stay"
    w = pitw(ct)
    goal = P(11 + w, 4)
    pos = ct.get_position()
    if me.mem.get("pos") != pos and me.mem.get("n", 0) < 12:
        me.mem["pos"] = pos
        me.mem["n"] = me.mem.get("n", 0) + 1
        log(ct, me, "pos=%s hp=%d %s" % (tuple(pos), ct.get_hp(), cds(ct)))
    if pos != goal:
        d = pos.cardinal_direction_to(goal)
        if ct.can_move(d):
            ct.move(d)
        elif r % 20 == 0:
            log(ct, me, "cannot move %s toward %s from %s: next %s" % (d.value, tuple(goal), tuple(pos), tile(ct, pos.add(d))))
        return "stay" if r < 200 else "end"
    core = P(12 + w, 4)
    k = me.mem.get("k", 0)
    if k < 3:
        me.mem["k"] = k + 1
        before = tile(ct, core)
        ok = ct.can_fire(core)
        if ok:
            ct.fire(core)
        n = P(pos.x, pos.y - 1)
        log(ct, me, "next to enemy core: before %s can_fire=%s after %s | at (%d,%d): can_build gunner=%s sentinel=%s spike=%s launcher=%s mine=%s barrier=%s conveyor=%s" % (
            before, ok, tile(ct, core), n.x, n.y, ct.can_build_gunner(n, E), ct.can_build_sentinel(n, E), ct.can_build_spike(n), ct.can_build_launcher(n),
            ct.can_build_mine(n), ct.can_build_barrier(n), ct.can_build_conveyor(n, E)))
        return "stay"
    return "end"


def g5_core(ct, me):
    r = ct.get_current_round()
    if r == 0:
        log(ct, me, "pos=%s map=%dx%d pit=%s pit_crossable=%s" % (tuple(ct.get_position()), ct.get_map_width(), ct.get_map_height(), ct.get_pit(), ct.pit_crossable()))
        vis = ct.get_nearby_tiles()
        log(ct, me, "sees void tiles: %s" % sorted(set(p.x for p in vis if ct.get_tile_env(p) == Environment.VOID)))
    u = ct.get_unit_count()
    if me.mem.get("u") != u:
        log(ct, me, "units %s -> %d" % (me.mem.get("u"), u))
        me.mem["u"] = u
    hp = ct.get_hp()
    if me.mem.get("hp", 500) != hp:
        log(ct, me, "core hp %d -> %d" % (me.mem.get("hp", 500), hp))
    me.mem["hp"] = hp


CORE["g5"] = g5_core
TURRET[("g5", "A", "launcher")] = g5_launcher
SPAWN[("g5", "A")] = [(0, P(4, 3))]
SPAWN[("g5", "B")] = []
BOT[("g5", "A", 0)] = [("go", P(5, 3)), ("do", builds_at(P(6, 3), "empty tile, all build types")), ("do", build("launcher", P(6, 3))), ("do", g5_after)]


# ---------------------------------------------------------------- g6: enemy harvester feeding my conveyor chain (share)
def g6_core(ct, me):
    r = ct.get_current_round()
    if r in (0, 100, 300, 500, 999):
        log(ct, me, "Ti=%d scale=%s" % (ct.get_global_resources(), ct.get_scale_percent()))


CORE["g6"] = g6_core
SPAWN[("g6", "A")] = [(0, P(4, 5))]
SPAWN[("g6", "B")] = [(0, P(11, 6))]
# B: harvester on (11,5), orthogonally adjacent to its core tile (12,5): delivers directly.
BOT[("g6", "B", 0)] = [("do", build("harvester", P(11, 5))), ("go", P(11, 7)), ("go", P(14, 7))]
# A: conveyor chain (10,5) -> (4,5) facing west into core tile (3,5); (10,5) touches B's harvester.
_a = [("wait", 6), ("go", P(9, 5))]
for _x in range(10, 5, -1):
    _a += [("go", P(_x - 1, 5)), ("do", build("conveyor", P(_x, 5), W))]
_a += [("go", P(5, 4)), ("do", build("conveyor", P(5, 5), W)), ("go", P(4, 4)), ("do", build("conveyor", P(4, 5), W)), ("do", say("chain complete"))]
BOT[("g6", "A", 0)] = _a


# ---------------------------------------------------------------- g7: sentinel fired at its own team's barrier
def g7_sentinel(ct, me):
    T = [P(7, 1), P(8, 1), P(9, 1), P(10, 1), P(11, 1)]
    me.idx = "S"
    shots = me.mem.get("shots", 0)
    if shots < 3 and ct.can_fire(P(7, 1)):
        before = line(ct, T)
        am = ct.get_global_ammo()
        ct.fire(P(7, 1))
        me.mem["shots"] = shots + 1
        log(ct, me, "FIRED at own barrier (7,1): ammo %d->%d %s\n      before %s\n      after  %s" % (am, ct.get_global_ammo(), cds(ct), before, line(ct, T)))


CORE["g7"] = g3_core
TURRET[("g7", "A", "sentinel")] = g7_sentinel
SPAWN[("g7", "A")] = SPAWN[("g3", "A")][:2]
SPAWN[("g7", "B")] = SPAWN[("g3", "B")][:1]
for _k in (("A", 0), ("A", 1), ("B", 0)):
    BOT[("g7",) + _k] = BOT[("g3",) + _k]


# ---------------------------------------------------------------- g8: sentinel across a 4-wide pit on an economy-mode map
def g8_sentinel(ct, me):
    me.idx = "S"
    T = [P(x, 3) for x in range(8, 13)]
    if "init" not in me.mem:
        me.mem["init"] = 1
        log(ct, me, "first run pos=%s dir=%s attackable=%s pit=%s pit_crossable=%s" % (tuple(ct.get_position()), ct.get_direction().value,
                                                                                    sorted((p.x, p.y) for p in ct.get_attackable_tiles()), ct.get_pit(), ct.pit_crossable()))
    t = P(12, 3)
    key = (ct.can_fire(t), tile(ct, t))
    if me.mem.get("key") != key:
        me.mem["key"] = key
        log(ct, me, "can_fire((12,3))=%s ammo=%d | %s" % (key[0], ct.get_global_ammo(), line(ct, T)))
    if ct.get_tile_building_id(t) is not None and ct.can_fire(t) and me.mem.get("shots", 0) < 3:
        before = tile(ct, t)
        ct.fire(t)
        me.mem["shots"] = me.mem.get("shots", 0) + 1
        log(ct, me, "FIRED across the pit at (12,3): before %s | after %s | ammo=%d" % (before, tile(ct, t), ct.get_global_ammo()))


CORE["g8"] = g3_core
TURRET[("g8", "A", "sentinel")] = g8_sentinel
SPAWN[("g8", "A")] = [(0, P(4, 3)), (1, P(4, 5))]
SPAWN[("g8", "B")] = [(0, P(15, 4))]
BOT[("g8", "A", 0)] = BOT[("g3", "A", 0)]
BOT[("g8", "A", 1)] = [("go", P(4, 6)), ("go", P(7, 6)), ("go", P(7, 2)), ("do", build("sentinel", P(7, 3), E))]
BOT[("g8", "B", 0)] = [("go", P(13, 3)), ("do", build("barrier", P(12, 3))), ("do", hp_watch(100))]


# ---------------------------------------------------------------- g9: is an enemy mine detectable?
def g9_look(tag, t):
    def f(ct, me):
        log(ct, me, "%s %s: is_tile_empty=%s is_tile_passable=%s building_id=%s can_fire=%s can_build barrier=%s conveyor=%s mine=%s sentinel=%s | Ti=%d %s" % (
            tag, tile(ct, t), ct.is_tile_empty(t), ct.is_tile_passable(t), ct.get_tile_building_id(t), ct.can_fire(t), ct.can_build_barrier(t),
            ct.can_build_conveyor(t, N), ct.can_build_mine(t), ct.can_build_sentinel(t, N), ct.get_global_resources(), cds(ct)))
        return "end"
    return f


def g9_hit(t):
    def f(ct, me):
        ok = ct.can_fire(t)
        ti = ct.get_global_resources()
        if ok:
            ct.fire(t)
        log(ct, me, "hit (%d,%d): can_fire=%s Ti %d->%d" % (t.x, t.y, ok, ti, ct.get_global_resources()))
        return "end"
    return f


SPAWN[("g9", "A")] = [(0, P(4, 3))]
SPAWN[("g9", "B")] = [(0, P(11, 4))]
BOT[("g9", "B", 0)] = [("go", P(8, 5)), ("do", build("mine", P(8, 4))), ("go", P(9, 5))]
BOT[("g9", "A", 0)] = [("go", P(7, 4)), ("wait", 20), ("do", g9_look("enemy mine tile", P(8, 4))), ("do", g9_look("truly empty tile", P(7, 3))),
                       ("do", g9_hit(P(8, 4))), ("do", g9_hit(P(8, 4))), ("do", g9_hit(P(8, 4))), ("do", g9_hit(P(8, 4))),
                       ("do", g9_look("after the hits", P(8, 4)))]


# ---------------------------------------------------------------- g10: uncaught exception in a core
def g10_core(ct, me):
    r = ct.get_current_round()
    if r in (0, 4, 6, 7, 20, 999):
        log(ct, me, "alive, Ti=%d units=%d" % (ct.get_global_resources(), ct.get_unit_count()))


CORE["g10"] = g10_core
SPAWN[("g10", "A")] = []
SPAWN[("g10", "B")] = [(0, P(11, 4)), (8, P(11, 6))]
BOT[("g10", "B", 0)] = [("do", hp_watch(12)), ("do", say("bot still running at round 12"))]
