"""F5 conveyor-steal probe bot. ROLE is substituted by gen_bots.py.
Coordinates below are written for the layout 'victim = west core (1,1), thief = east core (17,1)' on cs20x10;
a bot whose core is on the other side mirrors x (x' = W-1-x, directions EAST<->WEST).
victim: conveyor (3,1) facing WEST into own core, then harvester on Ti ore (4,1). Core logs, every round, the
  stored stack id on (3,1) (ours) and on (4,0) (enemy slot), then resigns at END_ROUND.
victim2: like victim but with a second own conveyor (4,2) facing WEST -> (3,2) WEST -> core, so the harvester has
  two own accepting neighbours ((3,1), (4,2)) plus the enemy slot (4,0). Core also logs (4,2) as ours2.
thief_drain:   enemy chain (17,0) SOUTH into own core, (16..4,0) EAST; (4,0) touches the victim harvester from the north.
thief_deadend: only (4,0) facing EAST, nothing after it.
thief_facing:  only (4,0) facing SOUTH (its output side is the harvester).
Thief core logs the stack id on (17,0) every round."""
import sys
from collections import deque
from fcode import Direction, EntityType, Position

ROLE = "thief_deadend"
END_ROUND = 400
W = 20
CARD = [Direction.NORTH, Direction.EAST, Direction.SOUTH, Direction.WEST]
D = {"N": Direction.NORTH, "E": Direction.EAST, "S": Direction.SOUTH, "W": Direction.WEST}


def log(ct, msg):
    print("F5 r=%d role=%s id=%d %s" % (ct.get_current_round(), ROLE, ct.get_id(), msg), file=sys.stderr)


class Player:
    def __init__(self):
        self.flip = None
        self.jobs = None
        self.spawned = False

    def P(self, x, y):
        return Position(W - 1 - x if self.flip else x, y)

    def Dir(self, c):
        if self.flip and c in "EW":
            c = "W" if c == "E" else "E"
        return D[c]

    def run(self, ct):
        try:
            if self.flip is None:
                west = ct.get_position().x < W // 2
                if ct.get_entity_type() != EntityType.CORE:
                    west = ct.get_position().x < W // 2
                # victim layout assumes victim west; thief layout assumes thief east
                self.flip = (not west) if ROLE.startswith("victim") else west
            t = ct.get_entity_type()
            if t == EntityType.CORE:
                self.core(ct)
            elif t == EntityType.BUILDER_BOT:
                self.builder(ct)
        except Exception as e:
            log(ct, "EXC %r" % (e,))

    def sid(self, ct, p):
        if not ct.is_in_vision(p):
            return "nv"
        b = ct.get_tile_building_id(p)
        if b is None:
            return "nob"
        try:
            s = ct.get_stored_resource_id(b)
        except Exception as e:
            return "err:%r" % (e,)
        return "%s:%s:%s" % (ct.get_entity_type(b).name, "own" if ct.get_team(b) == ct.get_team() else "enemy", s)

    def core(self, ct):
        r = ct.get_current_round()
        if r == 0:
            log(ct, "core pos=%s flip=%s ti=%d" % (ct.get_position(), self.flip, ct.get_global_resources()))
        if not self.spawned:
            sp = self.P(3, 2) if ROLE.startswith("victim") else self.P(16, 0)
            cands = [sp] + [ct.get_position().add(d) for d in Direction if d != Direction.CENTRE]
            for c in cands:
                if ct.can_spawn(c):
                    ct.spawn_builder(c)
                    self.spawned = True
                    log(ct, "spawned builder at %s" % (c,))
                    break
        if ROLE.startswith("victim"):
            h = ct.get_tile_building_id(self.P(4, 1))
            log(ct, "OBS ours=%s ours2=%s enemy=%s harv=%s ti=%d" % (self.sid(ct, self.P(3, 1)), self.sid(ct, self.P(4, 2)), self.sid(ct, self.P(4, 0)),
                                                         "none" if h is None else ct.get_entity_type(h).name,
                                                         ct.get_global_resources()))
            if r >= END_ROUND:
                log(ct, "resign at END_ROUND")
                ct.resign("probe done")
        else:
            log(ct, "OBS sink=%s ti=%d" % (self.sid(ct, self.P(17, 0)), ct.get_global_resources()))

    def make_jobs(self):
        # job = (kind, target, dir, stand)
        if ROLE == "victim":
            return [("conv", self.P(3, 1), self.Dir("W"), self.P(3, 2)),
                    ("harv", self.P(4, 1), None, self.P(4, 2)),
                    ("park", None, None, self.P(6, 7))]
        if ROLE == "victim2":
            return [("conv", self.P(3, 1), self.Dir("W"), self.P(3, 2)),
                    ("conv", self.P(3, 2), self.Dir("W"), self.P(3, 3)),
                    ("conv", self.P(4, 2), self.Dir("W"), self.P(4, 3)),
                    ("harv", self.P(4, 1), None, self.P(4, 2)),
                    ("park", None, None, self.P(6, 7))]
        if ROLE == "thief_drain":
            j = [("conv", self.P(17, 0), self.Dir("S"), self.P(16, 0))]
            for x in range(16, 4, -1):
                j.append(("conv", self.P(x, 0), self.Dir("E"), self.P(x - 1, 0)))
            j.append(("conv", self.P(4, 0), self.Dir("E"), self.P(3, 0)))
            j.append(("park", None, None, self.P(10, 7)))
            return j
        if ROLE == "thief_deadend":
            return [("conv", self.P(4, 0), self.Dir("E"), self.P(3, 0)), ("park", None, None, self.P(10, 7))]
        if ROLE == "thief_facing":
            return [("conv", self.P(4, 0), self.Dir("S"), self.P(3, 0)), ("park", None, None, self.P(10, 7))]
        return []

    def step_to(self, ct, goal):
        me = ct.get_position()
        if me == goal or ct.get_move_cooldown() != 0:
            return
        H = ct.get_map_height()

        def ok(p):
            if not (0 <= p.x < W and 0 <= p.y < H):
                return False
            if p == goal:
                return (not ct.is_in_vision(p)) or ct.is_tile_passable(p)
            return (not ct.is_in_vision(p)) or ct.is_tile_passable(p)
        prev = {(me.x, me.y): None}
        q = deque([me])
        while q:
            c = q.popleft()
            if c == goal:
                break
            for d in CARD:
                n = c.add(d)
                if (n.x, n.y) not in prev and ok(n):
                    prev[(n.x, n.y)] = (c, d)
                    q.append(n)
        if (goal.x, goal.y) not in prev:
            return
        c = goal
        first = None
        while prev[(c.x, c.y)] is not None:
            pc, d = prev[(c.x, c.y)]
            first = d
            c = pc
        if first is not None and ct.can_move(first):
            ct.move(first)

    def builder(self, ct):
        if self.jobs is None:
            self.jobs = self.make_jobs()
        if not self.jobs:
            return
        kind, tgt, d, stand = self.jobs[0]
        me = ct.get_position()
        if me != stand:
            self.step_to(ct, stand)
            return
        if kind == "park":
            log(ct, "parked at %s" % (me,))
            self.jobs.pop(0)
            return
        if kind == "conv":
            if ct.can_build_conveyor(tgt, d):
                ct.build_conveyor(tgt, d)
                log(ct, "built CONVEYOR at %s facing %s" % (tgt, d))
                self.jobs.pop(0)
        elif kind == "harv":
            if ct.can_build_harvester(tgt):
                ct.build_harvester(tgt)
                log(ct, "built HARVESTER at %s" % (tgt,))
                self.jobs.pop(0)
