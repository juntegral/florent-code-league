"""Probe bot (never submit) for the six mine questions of rules/probe-mines-2026-11-26.md (P41-P44). Run as both teams
on rules/probes/maps/los16x12.map26 (16x12 mirror-x; cores A footprint (1..2,1..2), B (13..14,1..2); voltium ore (3,1),
(3,2); walls (3,6), (3,10), (2,11), (3,11) and mirrors). MQ_PART picks the part; lines start MQ.

MQ_PART=enemy (P41, questions 1 and 2): A's builder (spawned on (3,3)) lays six mines on (6,3)..(6,8). From round 45
  B's builder (spawned on (12,3)) walks along x=7 and on (7,y) stands orthogonally next to (6,y) and diagonally next
  to (6,y-1), (6,y+1). On every (7,y) it prints every can_build_* (and can_destroy, can_fire, is_tile_empty, bid, pass)
  for (6,y), then tries one build: y=3 spike, 4 barrier, 5 mine, 6 conveyor, 7 gunner (GameError caught, Ti and scale
  before/after); on (7,8) it only prints and then moves WEST onto the mine tile (6,8). A's builder parks on (4,5) and
  prints what A sees on the six tiles whenever it changes.
MQ_PART=destroy (P42, question 3): A's builder on (3,3) lays a mine on (3,4); once can_act it calls can_destroy,
  destroy and build_barrier on that tile in one round, printing can_act, Ti and scale around each call; then the
  same on (4,3) with destroy + build_mine.
MQ_PART=gun (P43, question 4): as P35 (harvesters feed ammo); gunner G on (1,4) facing EAST (line (2,4), (3,4), (4,4));
  B builds a barrier on (4,4); A then lays a mine on (3,4) (from (3,5)). G prints get_gunner_target, can_fire per
  line tile and the line every round, and calls fire((4,4)) once the mine stands.
MQ_PART=spawn (P44, question 5): A's builder on (3,3) lays a mine on the ring tile (2,3); the core then prints
  can_spawn((2,3)), spawns a second builder there and prints the state; both builders print what they see.
"""
import os
import sys
from collections import deque

from fcode import Direction, EntityType, GameError, Position, Team

PART = os.environ.get("MQ_PART", "enemy")
W, H = 16, 12
WALLS = {(3, 6), (3, 10), (2, 11), (3, 11), (12, 6), (12, 10), (13, 11), (12, 11)}
CORES = {(x, y) for x in (1, 2, 13, 14) for y in (1, 2)}
CARD = (Direction.NORTH, Direction.EAST, Direction.SOUTH, Direction.WEST)
DXY = {Direction.NORTH: (0, -1), Direction.EAST: (1, 0), Direction.SOUTH: (0, 1), Direction.WEST: (-1, 0)}
END = {"enemy": 80, "destroy": 9, "gun": 40, "spawn": 9}[PART]
START_B = 45          # enemy part: round from which B's builder acts (A's mines stand long before)
MINES = [(6, y) for y in range(3, 9)]


def say(ct, role, *a):
    print("MQ", "r=%d" % ct.get_current_round(), "A" if ct.get_team() == Team.A else "B", role, *a, file=sys.stderr)


def hp_of(ct, x, y):
    """'(x,y)=bld[type team hp] bot[team hp]' as this unit sees the tile."""
    p = Position(x, y)
    if not ct.is_in_vision(p):
        return "(%d,%d)=novis" % (x, y)
    s = "(%d,%d)=" % (x, y)
    b = ct.get_tile_building_id(p)
    s += "bld[%s %s hp%d]" % (ct.get_entity_type(b).value, ct.get_team(b).name, ct.get_hp(b)) if b is not None else "bld[-]"
    u = ct.get_tile_builder_bot_id(p)
    s += " bot[%s hp%d]" % (ct.get_team(u).name, ct.get_hp(u)) if u is not None else " bot[-]"
    return s


def tryit(f, *a):
    try:
        return "ok %s" % (f(*a),)
    except GameError as e:
        return "GameError(%s)" % e


def can_flags(ct, p):
    """Every can_build_* on tile p plus can_destroy / can_fire, as one text."""
    out = []
    for name, f in (("conveyor", lambda: ct.can_build_conveyor(p, Direction.NORTH)),
                    ("splitter", lambda: ct.can_build_splitter(p, Direction.NORTH)),
                    ("barrier", lambda: ct.can_build_barrier(p)),
                    ("mine", lambda: ct.can_build_mine(p)),
                    ("spike", lambda: ct.can_build_spike(p)),
                    ("launcher", lambda: ct.can_build_launcher(p)),
                    ("gunner", lambda: ct.can_build_gunner(p, Direction.WEST)),
                    ("sentinel", lambda: ct.can_build_sentinel(p, Direction.WEST)),
                    ("destroy", lambda: ct.can_destroy(p)),
                    ("fire", lambda: ct.can_fire(p))):
        try:
            out.append("can_%s=%s" % (name, f()))
        except GameError as e:
            out.append("can_%s=GameError(%s)" % (name, e))
    return " ".join(out)


def view(ct, p):
    return "is_tile_empty=%s bid=%s passable=%s" % (ct.is_tile_empty(p), ct.get_tile_building_id(p), ct.is_tile_passable(p))


class Player:
    def __init__(self):
        self.role = None
        self.spawned = 0
        self.k = 0          # task / stage index
        self.stay = 0
        self.last = None
        self.done = False
        self.flag_round = None
        self.shot = False
        self.arr = -1

    def run(self, ct):
        try:
            self.body(ct)
        except Exception as e:  # never let a probe unit die silently
            say(ct, self.role or "?", "uncaught %s(%s)" % (type(e).__name__, e))

    def body(self, ct):
        et = ct.get_entity_type()
        team = "A" if ct.get_team() == Team.A else "B"
        r = ct.get_current_round()
        if et == EntityType.CORE:
            self.role = "core"
            self.core(ct, team, r)
        elif et == EntityType.BUILDER_BOT:
            if self.role is None:
                p = ct.get_position()
                self.role = "builder(%d,%d)" % (p.x, p.y)
                say(ct, self.role, "first run id %d hp=%d" % (ct.get_id(), ct.get_hp()))
            getattr(self, "%s_%s" % (PART, team))(ct, r)
        elif et == EntityType.GUNNER and team == "A" and PART == "gun":
            self.gunner(ct, r)

    # ------------------------------------------------------------ cores
    def core(self, ct, team, r):
        if team == "A" and r >= END:
            say(ct, "core", "resign at r%d" % r)
            ct.resign("probe done")
            return
        if PART == "gun" and team == "A":
            v = ct.get_global_voltium()
            if v > 0 and ct.can_convert_ammo(v):
                ct.convert_ammo(v)
        want = 1 if (team == "B" and PART in ("enemy", "gun")) or team == "A" else 0
        if self.spawned < want:
            p = Position(3, 3) if team == "A" else Position(12, 3)
            if ct.can_spawn(p):
                i = ct.spawn_builder(p)
                self.spawned += 1
                say(ct, "core", "spawned id %d at (%d,%d) scale=%r Ti=%d" % (i, p.x, p.y, ct.get_scale_percent(), ct.get_global_resources()))
        if PART == "spawn" and team == "A" and self.spawned == 1:
            if ct.read_store(0) == 1:
                t = Position(2, 3)
                ti0, u0 = ct.get_global_resources(), ct.get_unit_count()
                say(ct, "core", "own mine tile (2,3): %s | %s can_spawn=%s Ti=%d units=%d" % (
                    hp_of(ct, 2, 3), view(ct, t), ct.can_spawn(t), ti0, u0))
                res = tryit(ct.spawn_builder, t)
                say(ct, "core", "spawn_builder((2,3)) -> %s | %s | Ti %d->%d units %d->%d scale=%r" % (
                    res, hp_of(ct, 2, 3), ti0, ct.get_global_resources(), u0, ct.get_unit_count(), ct.get_scale_percent()))
                self.spawned = 2
                self.flag_round = r
        elif PART == "spawn" and team == "A" and self.spawned == 2 and r == self.flag_round + 3:
            say(ct, "core", "after spawn: %s units=%d" % (hp_of(ct, 2, 3), ct.get_unit_count()))

    # ------------------------------------------------------------ walking
    def path_step(self, ct, goals):
        me = ct.get_position()
        start = (me.x, me.y)
        if start in goals:
            return "here"

        def free(x, y):
            if not (0 <= x < W and 0 <= y < H) or (x, y) in WALLS or (x, y) in CORES:
                return False
            p = Position(x, y)
            return ct.is_tile_passable(p) if ct.is_in_vision(p) else True

        prev = {start: None}
        dq = deque([start])
        while dq:
            c = dq.popleft()
            if c in goals:
                while prev[c] != start:
                    c = prev[c]
                for d in CARD:
                    if (start[0] + DXY[d][0], start[1] + DXY[d][1]) == c:
                        return d
                return None
            for d in CARD:
                n = (c[0] + DXY[d][0], c[1] + DXY[d][1])
                if n not in prev and free(*n):
                    prev[n] = c
                    dq.append(n)
        return None

    def go(self, ct, goals):
        d = self.path_step(ct, goals)
        if d == "here":
            return True
        if d is not None and ct.can_move(d):
            ct.move(d)
            me = ct.get_position()
            return (me.x, me.y) in goals
        return False

    def run_tasks(self, ct, tasks):
        """Task list (kind, pos, dir, stand): build kind on pos from stand (or any orthogonal neighbour); 'stand'."""
        if self.k >= len(tasks):
            return
        kind, pos, extra, stand = tasks[self.k]
        x, y = pos
        if kind == "stand":
            if self.go(ct, {pos}):
                self.stay += 1
                if self.stay > extra:
                    self.k += 1
                    self.stay = 0
            return
        if kind == "gate":      # wait until the enemy building shows on pos, then 'extra' more rounds
            b = ct.get_tile_building_id(Position(x, y)) if ct.is_in_vision(Position(x, y)) else None
            if b is not None and ct.get_team(b) != ct.get_team():
                self.stay += 1
                if self.stay > extra:
                    self.k += 1
                    self.stay = 0
            return
        goals = {stand} if stand else {(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))}
        if not self.go(ct, goals):
            return
        p = Position(x, y)
        can = getattr(ct, "can_build_" + kind)
        act = getattr(ct, "build_" + kind)
        args = (p,) if extra is None else (p, extra)
        if can(*args):
            s0 = ct.get_scale_percent()
            t0 = ct.get_global_resources()
            i = act(*args)
            say(ct, self.role, "built %s id %s at (%d,%d) from %s: scale %r->%r Ti %d->%d" % (
                kind, i, x, y, ct.get_position(), s0, ct.get_scale_percent(), t0, ct.get_global_resources()))
            self.k += 1

    # ------------------------------------------------------------ part enemy (P41)
    def enemy_A(self, ct, r):
        if self.k < len(MINES):
            self.run_tasks(ct, [("mine", m, None, (5, m[1])) for m in MINES])
            return
        if not self.go(ct, {(4, 5)}):
            return
        s = " ".join(hp_of(ct, *m) for m in MINES)
        if s != self.last:
            say(ct, self.role, "own view %s" % s)
            self.last = s

    ORDER = ((3, "spike"), (4, "barrier"), (5, "mine"), (6, "conveyor"), (7, "gunner"), (8, "walk"))

    def enemy_B(self, ct, r):
        me = ct.get_position()
        if r < START_B:
            return
        if self.k >= len(self.ORDER):
            if not self.done:
                self.done = True
                say(ct, self.role, "end pos=(%d,%d) hp=%d" % (me.x, me.y, ct.get_hp()))
            return
        y, what = self.ORDER[self.k]
        if not self.go(ct, {(7, y)}):
            if (ct.get_position().x, ct.get_position().y) != (7, y):
                return
        if self.stay == 0:
            self.stay = 1       # arrived this round
            self.arr = r
            say(ct, self.role, "at (7,%d) hp=%d cooldowns move=%s act=%s" % (y, ct.get_hp(), ct.get_move_cooldown(), ct.get_action_cooldown()))
        if self.arr == r:
            return              # a builder that has moved this round cannot build / move again: act next round (control tile shows it)
        t = Position(6, y)
        if self.stay == 1 and not ct.can_act() and what != "walk":
            return
        if self.stay == 1:
            self.stay = 2
            say(ct, self.role, "T(6,%d) B-view: %s | %s" % (y, view(ct, t), can_flags(ct, t)))
            say(ct, self.role, "control (8,%d) empty tile, B-view: %s | %s" % (y, view(ct, Position(8, y)), can_flags(ct, Position(8, y))))
            ti0, sc0 = ct.get_global_resources(), ct.get_scale_percent()
            if what == "walk":
                say(ct, self.role, "walking WEST onto (6,%d): can_move=%s" % (y, ct.can_move(Direction.WEST)))
                res = tryit(ct.move, Direction.WEST)
                q = ct.get_position()
                try:
                    hp = ct.get_hp()
                except GameError as e:
                    hp = "GameError(%s)" % e
                say(ct, self.role, "move(WEST) -> %s; pos=(%d,%d) hp=%s Ti %d->%d" % (res, q.x, q.y, hp, ti0, ct.get_global_resources()))
                self.k += 1
                self.stay = 0
                return
            if what == "spike":
                res = tryit(ct.build_spike, t)
            elif what == "barrier":
                res = tryit(ct.build_barrier, t)
            elif what == "mine":
                res = tryit(ct.build_mine, t)
            elif what == "conveyor":
                res = tryit(ct.build_conveyor, t, Direction.NORTH)
            else:
                res = tryit(ct.build_gunner, t, Direction.WEST)
            say(ct, self.role, "build_%s((6,%d)) -> %s; Ti %d->%d scale %r->%r | B-view after %s | %s" % (
                what, y, res, ti0, ct.get_global_resources(), sc0, ct.get_scale_percent(), view(ct, t), hp_of(ct, 6, y)))
            self.k += 1
            self.stay = 0
            return

    # ------------------------------------------------------------ part destroy (P42)
    def destroy_A(self, ct, r):
        """stage 0 mine (3,4); 1 destroy+barrier there; 2 mine (4,3); 3 destroy+mine there; 4 look."""
        if self.k == 0:
            if ct.can_build_mine(Position(3, 4)):
                ct.build_mine(Position(3, 4))
                say(ct, self.role, "built mine (3,4): Ti=%d scale=%r can_act=%s" % (ct.get_global_resources(), ct.get_scale_percent(), ct.can_act()))
                self.k = 1
            return
        if self.k in (2,):
            if ct.can_act() and ct.can_build_mine(Position(4, 3)):
                ct.build_mine(Position(4, 3))
                say(ct, self.role, "built mine (4,3): Ti=%d scale=%r can_act=%s" % (ct.get_global_resources(), ct.get_scale_percent(), ct.can_act()))
                self.k = 3
            return
        if self.k in (1, 3):
            if not ct.can_act():
                say(ct, self.role, "waiting stage %d: action cooldown %d" % (self.k, ct.get_action_cooldown()))
                return
            t = Position(3, 4) if self.k == 1 else Position(4, 3)
            kind = "barrier" if self.k == 1 else "mine"
            ti0, sc0 = ct.get_global_resources(), ct.get_scale_percent()
            say(ct, self.role, "stage %d before: %s can_act=%s cooldown=%d Ti=%d scale=%r can_destroy=%s" % (
                self.k, hp_of(ct, t.x, t.y), ct.can_act(), ct.get_action_cooldown(), ti0, sc0, ct.can_destroy(t)))
            res = tryit(ct.destroy, t)
            say(ct, self.role, "destroy(%d,%d) -> %s; %s can_act=%s cooldown=%d Ti %d->%d scale %r->%r" % (
                t.x, t.y, res, hp_of(ct, t.x, t.y), ct.can_act(), ct.get_action_cooldown(), ti0, ct.get_global_resources(), sc0, ct.get_scale_percent()))
            ti1, sc1 = ct.get_global_resources(), ct.get_scale_percent()
            say(ct, self.role, "same round: can_build_%s=%s" % (kind, ct.can_build_barrier(t) if kind == "barrier" else ct.can_build_mine(t)))
            res = tryit(ct.build_barrier if kind == "barrier" else ct.build_mine, t)
            say(ct, self.role, "build_%s(%d,%d) -> %s; %s can_act=%s cooldown=%d Ti %d->%d scale %r->%r" % (
                kind, t.x, t.y, res, hp_of(ct, t.x, t.y), ct.can_act(), ct.get_action_cooldown(), ti1, ct.get_global_resources(), sc1, ct.get_scale_percent()))
            self.k += 1
            return
        if not self.done:
            self.done = True
            say(ct, self.role, "next round: (3,4) %s | (4,3) %s" % (hp_of(ct, 3, 4), hp_of(ct, 4, 3)))

    def destroy_B(self, ct, r):
        pass

    # ------------------------------------------------------------ part gun (P43)
    def gun_A(self, ct, r):
        self.run_tasks(ct, [("harvester", (3, 2), None, None), ("harvester", (3, 1), None, None),
                            ("gunner", (1, 4), Direction.EAST, None), ("gate", (4, 4), 3, None),
                            ("mine", (3, 4), None, (3, 5)), ("stand", (6, 1), 0, None)])

    def gun_B(self, ct, r):
        self.run_tasks(ct, [("barrier", (4, 4), None, (5, 4)), ("stand", (9, 6), 0, None)])

    def gunner(self, ct, r):
        p = ct.get_position()
        tiles = [(p.x + i, p.y) for i in range(1, 4)]
        t = ct.get_gunner_target()
        line = " | ".join(hp_of(ct, x, y) for x, y in tiles)
        mine_there = ct.get_tile_building_id(Position(3, 4)) is not None
        txt = "target=%s can_fire %s | %s" % ("None" if t is None else "(%d,%d)" % (t.x, t.y),
                                              " ".join("(%d,%d):%s" % (x, y, ct.can_fire(Position(x, y))) for x, y in tiles), line)
        if txt != self.last:
            self.last = txt
            say(ct, "gunner", "ammo=%d can_act=%s %s" % (ct.get_global_ammo(), ct.can_act(), txt))
        if mine_there and not self.shot and ct.get_global_ammo() >= 4 and ct.can_act():
            self.shot = True
            a0 = ct.get_global_ammo()
            res = tryit(ct.fire, Position(4, 4))
            say(ct, "gunner", "fire((4,4)) with the own mine on (3,4) -> %s; ammo %d->%d | %s" % (
                res, a0, ct.get_global_ammo(), hp_of(ct, 4, 4)))

    # ------------------------------------------------------------ part spawn (P44)
    def spawn_A(self, ct, r):
        if self.role == "builder(3,3)":
            if self.k == 0 and ct.can_build_mine(Position(2, 3)):
                ct.build_mine(Position(2, 3))
                ct.write_store(0, 1)
                self.k = 1
                say(ct, self.role, "built mine on ring tile (2,3), Ti=%d" % ct.get_global_resources())
            elif r in (2, 8):
                say(ct, self.role, "sees %s" % hp_of(ct, 2, 3))
        elif r in (3, 8):
            p = ct.get_position()
            say(ct, self.role, "pos=(%d,%d) hp=%d sees %s" % (p.x, p.y, ct.get_hp(), hp_of(ct, 2, 3)))

    def spawn_B(self, ct, r):
        pass
