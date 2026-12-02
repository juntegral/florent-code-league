"""race.own_rt (docs/build-own-econ-plan-2026-12-02.md 7절): our own economy planner, run inside the bot from round 0 on a
map we have no table for. No copied order, no map table: each unit reads the board as it sees it, the planner
(econ_rt_plan.py = a byte copy of tools/econ_plan/rt_planner.py, game-free) picks ores and conveyor routes by BFS, and
the builders lay them; contact with the enemy hands every unit to normal play (race_sched's DROP word).

Coordination: the units do not share module globals (first runs: four builders picked the same ore), so each keeps its
own Planner and they talk through the team store: the core names each new builder's index (S_NEWID / S_NEWNUM), builder
k writes the ore it works on (slot 4+k) and the inlets its routes use (slot 8+k), joins only its own routes (it knows
their loads); a planned tile found taken gives the job back and the ore is planned again; two builders on one ore: the
higher index gives way. An idle builder (no ore known, no unseen tile on our side) self-destructs (+20 % cost scale).
Pulse (destroy and rebuild a harvester each round while the stock pays; tiebreak 1 counts only delivered Ti): builder 0,
on a route of its own, when no enemy can reach us (a pit no throw crosses) or from PULSE_LATE with no contact.
Marks: "own-rt core r0 WxH", "own-rt pick b<k> r<round> ore x,y len n", "own-rt pulse-route ...", "own-rt drop ..."."""
from fcode import Direction, EntityType, Environment, Position

import comms
from econ_rt_plan import N4, Planner

DROP = 0x7ACE0D20      # race_sched.DROP: every race unit plays on as a normal unit
ENEMY_R2 = 20
CORE_R2 = 36
PULSE_LATE = 300       # with no contact by this round the stock goes into pulses
PULSE_KEEP = 150       # before PULSE_LATE (contact still possible) the pulse leaves this stock
IDLE_DIE = 6           # rounds with nothing to do before a builder self-destructs
ENV = {Environment.EMPTY: 0, Environment.WALL: 1, Environment.ORE_TITANIUM: 2, Environment.ORE_VOLTIUM: 4,
       Environment.VOID: 5}
DIRS = {"north": Direction.NORTH, "east": Direction.EAST, "south": Direction.SOUTH, "west": Direction.WEST}
STEP = {(0, -1): Direction.NORTH, (1, 0): Direction.EAST, (0, 1): Direction.SOUTH, (-1, 0): Direction.WEST}
KIND = {"conveyor": EntityType.CONVEYOR, "harvester": EntityType.HARVESTER}


def see(ct, pl):
    try:
        for p in ct.get_nearby_tiles():
            t = (p.x, p.y)
            if t not in pl.env:
                pl.see_tile(t, ENV.get(ct.get_tile_env(p), 1))
        me = ct.get_team()
        for i in ct.get_nearby_buildings():
            et = ct.get_entity_type(i)
            if et != EntityType.CORE:
                q = ct.get_position(i)
                pl.see_building((q.x, q.y), ct.get_team(i) == me, et.value)
    except Exception:
        pass


def contact(ct, r2):
    me = ct.get_team()
    pos = ct.get_position()
    try:
        for i in ct.get_nearby_units():
            if ct.get_team(i) != me:
                p = ct.get_position(i)
                if (p.x - pos.x) ** 2 + (p.y - pos.y) ** 2 <= r2:
                    return True
    except Exception:
        return False
    return False


def safe_race(ct):
    """No enemy can reach us: a pit that no throw crosses (get_pit / pit_crossable)."""
    try:
        return ct.get_pit() is not None and not ct.pit_crossable()
    except Exception:
        return False


class RTCore:
    def __init__(self, ct, cfg, make_fallback):
        p = ct.get_position()
        self.core = (p.x, p.y)
        self.pl = Planner(ct.get_map_width(), ct.get_map_height(), self.core)
        self.mk = make_fallback
        self.fb = None
        self.n = 0
        self.nmax = 3
        self.mark = cfg["debug"]["mark"]
        if self.mark:
            print("own-rt core r%d %dx%d" % (ct.get_current_round(), self.pl.W, self.pl.H))

    def turn(self, ct):
        if self.fb is not None:
            self.fb.turn(ct)
            return
        pl = self.pl
        r = ct.get_current_round()
        see(ct, pl)
        if ct.read_store(comms.S_CTRL) == DROP or contact(ct, CORE_R2):
            ct.write_store(comms.S_CTRL, DROP)
            for j in range(2, 12):
                ct.write_store(j, 0)
            if self.mark:
                print("own-rt drop core r%d" % r)
            self.fb = self.mk(ct, None)
            return
        want = self.nmax
        if r > 15 and len(pl.free_ores()) >= 6:
            want = self.nmax + 1
        if self.n < want and (r < 3 or r > 15) and r < 400:
            tgt = self.target()
            cx, cy = self.core
            ring = [(x, y) for y in range(cy - 1, cy + 3) for x in range(cx - 1, cx + 3)
                    if (x, y) not in pl.foot and 0 <= x < pl.W and 0 <= y < pl.H]
            ring.sort(key=lambda t: abs(t[0] - tgt[0]) + abs(t[1] - tgt[1]))
            for t in ring:
                p = Position(t[0], t[1])
                if ct.can_spawn(p):
                    i = ct.spawn_builder(p)
                    ct.write_store(comms.S_NEWID, i & comms.M32)
                    ct.write_store(comms.S_NEWNUM, self.n)
                    self.n += 1
                    break

    def target(self):
        ores = self.pl.free_ores()
        if ores:
            return min(ores, key=lambda o: abs(o[0] - self.core[0]) + abs(o[1] - self.core[1]))
        return (self.pl.W - 1 - self.core[0], self.pl.H - 1 - self.core[1])


class RTBuilder:
    def __init__(self, ct, cfg, core, make_fallback):
        self.pl = Planner(ct.get_map_width(), ct.get_map_height(), core)
        self.mk = make_fallback
        self.fb = None
        self.job = None         # (ore, tiles, inlet) committed
        self.todo = None        # [(tile, kind, dir)] left to build
        self.idle = 0
        self.wait = 0
        self.pulsing = None     # (ore, last useful round)
        self.pulse_after = None
        self.mine_h = []
        self.last_done = None        # (ore, inlet) of the harvesters this builder planned
        self.mark = cfg["debug"]["mark"]
        self.id = ct.get_id()
        self.k = ct.read_store(comms.S_NEWNUM) if ct.read_store(comms.S_NEWID) == (self.id & comms.M32) else 9

    def drop(self, ct, why):
        ct.write_store(comms.S_CTRL, DROP)
        if self.mark:
            print("own-rt drop b%d r%d %s" % (self.k, ct.get_current_round(), why))
        self.fb = self.mk(ct, None)
        self.fb.turn(ct)

    def claims(self, ct):
        pl = self.pl
        pl.others_ores, pl.others_inl = set(), set()
        for j in range(4):
            if j != self.k:
                v = ct.read_store(4 + j)
                o = Planner.unpack_ore(v & 0xFFFF)
                if o is not None:
                    if v >> 16 & 1:
                        pl.dead_ore.add(o)        # another builder finished it (its last done ore, bit 16)
                    else:
                        pl.others_ores.add(o)
                pl.others_inl |= pl.inlets_of_mask(ct.read_store(8 + j))

    def give_up(self, bad=None):
        left = [t for t, kind, _d in self.todo if kind == "conveyor"] if self.todo else []
        if self.job is not None:
            self.pl.abort(self.job, bad=bad, left=left)
        self.job = self.todo = None

    def turn(self, ct):
        if self.fb is not None:
            self.fb.turn(ct)
            return
        pl = self.pl
        see(ct, pl)
        if ct.read_store(comms.S_CTRL) == DROP:
            self.drop(ct, "team")
            return
        if contact(ct, ENEMY_R2):
            self.drop(ct, "enemy")
            return
        r = ct.get_current_round()
        if self.mark and r in (150, 300, 450):
            print("own-rt state b%d r%d job %s todo %s pulse %s" % (self.k, r, self.job and self.job[0],
                                                                  self.todo and self.todo[:2], pl.pulse))
        self.claims(ct)
        if self.job is not None and self.job[0] in pl.others_ores:
            lower = [j for j in range(4) if j != self.k and ct.read_store(4 + j) == Planner.pack_ore(self.job[0])]
            if lower and min(lower) < self.k:
                pl.dead_ore.add(self.job[0])     # a lower index works on the same ore: give it up
                self.give_up()
        p = ct.get_position()
        pos = (p.x, p.y)
        if self.pulsing is not None:
            self.pulse_turn(ct, r)
            return
        if self.todo is None:
            job = pl.plan_pick(pos)
            if job is not None:
                pl.commit(job)
                o, tiles, inl = job
                self.job = job
                if self.k == 0 and not self.mine_h:
                    pl.cap_of[inl] = 1          # builder 0's first route is the pulse route: its harvester only
                self.mine_h.append((o, inl))
                self.todo = [(t, "conveyor", d) for t, d in tiles] + [(o, "harvester", None)]
                if self.mark:
                    print("own-rt pick b%d r%d ore %d,%d len %d" % (self.k, r, o[0], o[1], len(tiles)))
            elif self.k == 0 and pl.pulse is None and self.mine_h:
                pp = None
                if pp is None and self.mine_h:
                    # no route of its own: pulse my harvester whose inlet carries the fewest (spare room on it)
                    o = self.mine_h[0][0]       # the harvester alone on builder 0's first route
                    pl.pulse = (o, [])
                    self.todo = [(o, "stand", None)]
                    self.pulse_after = (o, 994)
                    if self.mark:
                        print("own-rt pulse-own b%d r%d ore %d,%d" % (self.k, r, o[0], o[1]))
                    pp = None
                elif pp is None and self.mark and not getattr(self, "pn", False):
                    self.pn = True
                    print("own-rt pulse-none b%d r%d inlets %s others %s" % (
                        self.k, r, sorted(t for t, d in pl.inlets if t not in pl.taken), sorted(pl.others_inl)))
                if pp is not None:
                    o, tiles = pp
                    self.todo = [(t, "conveyor", d) for t, d in tiles]
                    self.pulse_after = (o, 999 - len(tiles))
                    if self.mark:
                        print("own-rt pulse-route b%d r%d ore %d,%d len %d" % (self.k, r, o[0], o[1], len(tiles)))
        if self.k < 4:
            if self.job:
                ct.write_store(4 + self.k, Planner.pack_ore(self.job[0]))
            elif self.last_done is not None:
                ct.write_store(4 + self.k, Planner.pack_ore(self.last_done) | 1 << 16)
            ct.write_store(8 + self.k, pl.inlet_mask())
        if self.todo is None:
            goals = pl.frontier()
            if goals and self.step(ct, pos, goals):
                self.idle = 0
                return
            self.idle += 1
            if self.idle > IDLE_DIE and not (self.k == 0 and pl.pulse is None):    # builder 0 waits to pulse
                pass
                if self.mark:
                    print("own-rt idle-die b%d r%d" % (self.k, r))
                ct.self_destruct()
            return
        self.work(ct, pos)

    def work(self, ct, pos):
        pl = self.pl
        if self.todo and self.todo[0][1] == "stand":
            t = self.todo[0][0]
            if abs(t[0] - pos[0]) + abs(t[1] - pos[1]) == 1:
                self.todo = None
                self.pulsing, self.pulse_after = self.pulse_after, None
            elif not self.step(ct, pos, {(t[0] + dx, t[1] + dy) for dx, dy in N4}):
                self.todo = None
            return
        while self.todo:
            t, kind, d = self.todo[0]
            tp = Position(t[0], t[1])
            try:
                bid = ct.get_tile_building_id(tp) if ct.is_in_vision(tp) else None
            except Exception:
                bid = None
            if bid is None:
                break
            ok = ct.get_team(bid) == ct.get_team() and ct.get_entity_type(bid) == KIND[kind]
            if ok and kind == "conveyor":
                try:
                    ok = ct.get_direction(bid) == DIRS[d]
                except Exception:
                    ok = False
            if not ok:
                if kind == "harvester":
                    pl.dead_ore.add(t)
                    self.todo.pop(0)
                    continue
                self.give_up(bad=t)          # a planned route tile is taken: plan again
                return
            self.todo.pop(0)
        if not self.todo:
            if self.job is not None:
                self.last_done = self.job[0]
            self.todo = None
            self.job = None
            if self.pulse_after is not None:
                self.pulsing, self.pulse_after = self.pulse_after, None
            return
        t, kind, d = self.todo[0]
        if abs(t[0] - pos[0]) + abs(t[1] - pos[1]) == 1:
            tp = Position(t[0], t[1])
            et = KIND[kind]
            ex = DIRS[d] if d else None
            if ct.can_build(et, tp, ex):
                ct.build(et, tp, ex)
                self.todo.pop(0)
                self.wait = 0
            elif ct.get_global_resources() >= 200:
                self.wait += 1                     # money is not what stops it: something stands there
                if self.wait > 30:
                    self.wait = 0
                    if kind == "harvester":
                        pl.dead_ore.add(t)
                        self.todo.pop(0)
                    else:
                        self.give_up(bad=t)
            return
        goals = {(t[0] + dx, t[1] + dy) for dx, dy in N4}
        if not self.step(ct, pos, goals):
            if kind == "harvester":
                pl.dead_ore.add(t)
            self.give_up()

    def passable(self, ct, u):
        pl = self.pl
        if not pl.open(u) or u in pl.foot or u in pl.claimed:
            return False
        try:
            up = Position(u[0], u[1])
            if ct.is_in_vision(up):
                return ct.is_tile_passable(up)
        except Exception:
            return False
        return True

    def step(self, ct, pos, goals):
        if pos in goals:
            return True
        u = self.pl.walk_step(pos, goals, lambda x: self.passable(ct, x))
        if u is None:
            return False
        d = STEP[(u[0] - pos[0], u[1] - pos[1])]
        if ct.can_move(d):
            ct.move(d)
        return True

    def pulse_turn(self, ct, r):
        o, last = self.pulsing
        if r > last:
            ct.self_destruct()
            return
        if self.pl.others_ores:
            return          # another builder still lays a route: the stock is theirs first
        p = Position(o[0], o[1])
        keep = 0 if (safe_race(ct) or r >= PULSE_LATE) else PULSE_KEEP
        if ct.get_global_resources() < ct.get_harvester_cost() + keep:
            return
        try:
            bid = ct.get_tile_building_id(p)
            if bid is not None and ct.can_destroy(p) and ct.get_entity_type(bid) == EntityType.HARVESTER:
                ct.destroy(p)
            if ct.get_tile_building_id(p) is None and ct.can_build_harvester(p):
                ct.build_harvester(p)
        except Exception:
            return


def make_unit(ct, cfg, make_fallback):
    """An own-rt unit for this team, or None (after a drop new units are normal units)."""
    if ct.read_store(comms.S_CTRL) == DROP:
        return None
    et = ct.get_entity_type()
    if et == EntityType.CORE:
        return RTCore(ct, cfg, make_fallback)
    if et != EntityType.BUILDER_BOT:
        return None
    me = ct.get_team()
    for i in ct.get_nearby_buildings():
        if ct.get_entity_type(i) == EntityType.CORE and ct.get_team(i) == me:
            p = ct.get_position(i)
            return RTBuilder(ct, cfg, (p.x, p.y), make_fallback)
    return None
