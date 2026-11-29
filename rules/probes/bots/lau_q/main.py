"""Probe bot (never submit) for the launcher questions of argument 12 (docs/selection-argument-12.md 12.10 item 0: P45, P46).
Run as both teams on rules/probes/maps/los16x12.map26 (16x12 mirror-x; cores A (1..2,1..2), B (13..14,1..2); builders
spawn on (3,3) and (12,3); walls (3,6), (3,10), (2,11), (3,11) and mirrors). A plays the enemy launcher, B plays "our"
builder. LQ_PART picks the part; lines start LQ (stderr).

LQ_PART=pickup (P45, R-LAU-05 and its widening): A's builder lays a mine on M = (8,9) (from (8,8)) and builds a launcher on
  L = (8,6) (from (8,7)), then walks home to (4,4). Once B's builder sees the launcher it visits, in order and standing on
  each three rounds: (10,6) (Chebyshev 2, orthogonal), (10,8) (Chebyshev 2, diagonal), (10,7) (Chebyshev 2, knight), then
  steps onto (9,6) (Chebyshev 1, orthogonal; stands three rounds) and then onto (9,5) (Chebyshev 1, diagonal). B prints
  every move with its round. The launcher prints, every round it runs, each B builder it sees: tile, Chebyshev distance,
  can_launch(bot, (6,6)) (an empty tile at r2 4) and can_launch(bot, M). It throws only a bot on (9,5): launch(bot, M), in
  the round it finds it there. B's builder was spawned before the launcher, so it acts first in every round (doc:870): the
  round B steps onto (9,5) is the round the launcher finds it there (the widening: a later-born launcher picks a bot up in
  the round the bot walks in).
LQ_PART=fresh (P46, R-LAU-06): B's builder walks to (9,6) and stands. When A's builder (on (8,7)) has seen it there for two
  rounds it builds the launcher on L = (8,6) in round r (A's builder was spawned before B's, so in round r B's builder acts
  after the build). The launcher prints its first run round and, whenever it sees a B builder within Chebyshev 1, throws
  it to (6,6) (no mine: the throw is the event). B's builder prints the round it first sees an A launcher next to it; it
  stays in that round and steps EAST to (10,6) on its first turn of a later round (before the launcher's turn: B's builder
  is older). The launcher prints what it sees on that turn.
"""
import os
import sys
from collections import deque

from fcode import Direction, EntityType, GameError, Position, Team

PART = os.environ.get("LQ_PART", "pickup")
W, H = 16, 12
WALLS = {(3, 6), (3, 10), (2, 11), (3, 11), (12, 6), (12, 10), (13, 11), (12, 11)}
CORES = {(x, y) for x in (1, 2, 13, 14) for y in (1, 2)}
CARD = (Direction.NORTH, Direction.EAST, Direction.SOUTH, Direction.WEST)
DXY = {Direction.NORTH: (0, -1), Direction.EAST: (1, 0), Direction.SOUTH: (0, 1), Direction.WEST: (-1, 0)}
END = {"pickup": 80, "fresh": 50}[PART]
L = (8, 6)
M = (8, 9)
EMPTY_T = (6, 6)
VISITS = [((10, 6), 3), ((10, 8), 3), ((10, 7), 3), ((9, 6), 3), ((9, 5), 99)]   # (tile, rounds to stand)


def say(ct, role, *a):
    print("LQ", "r=%d" % ct.get_current_round(), "A" if ct.get_team() == Team.A else "B", role, *a, file=sys.stderr)


def tryit(f, *a):
    try:
        return "ok %s" % (f(*a),)
    except GameError as e:
        return "GameError(%s)" % e


def cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


class Player:
    def __init__(self):
        self.role = None
        self.spawned = 0
        self.k = 0
        self.stay = 0
        self.first_run = None
        self.thrown = False
        self.seen_l = None
        self.stepped = False
        self.watch = 0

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
            if team == "A" and r >= END:
                say(ct, "core", "resign at r%d" % r)
                ct.resign("probe done")
                return
            if self.spawned < 1:
                p = Position(3, 3) if team == "A" else Position(12, 3)
                if ct.can_spawn(p):
                    i = ct.spawn_builder(p)
                    self.spawned += 1
                    say(ct, "core", "spawned id %d at (%d,%d)" % (i, p.x, p.y))
        elif et == EntityType.BUILDER_BOT:
            if self.role is None:
                p = ct.get_position()
                self.role = "builder(%d,%d)" % (p.x, p.y)
                say(ct, self.role, "first run id %d" % ct.get_id())
            getattr(self, "%s_%s" % (PART, team))(ct, r)
        elif et == EntityType.LAUNCHER and team == "A":
            self.launcher(ct, r)

    # ------------------------------------------------------------ walking (mine_q's BFS)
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

    def go(self, ct, goal, log=False):
        """One step towards goal; True when standing on it. log: print the move with its round (B)."""
        d = self.path_step(ct, {goal})
        if d == "here":
            return True
        if d is not None and ct.can_move(d):
            ct.move(d)
            me = ct.get_position()
            if log:
                say(ct, self.role, "moved %s to (%d,%d) cheb_to_L=%d" % (d.name, me.x, me.y, cheb((me.x, me.y), L)))
            return (me.x, me.y) == goal
        return False

    def launcher_seen(self, ct):
        """An A launcher within Chebyshev 1 of me (B's view)."""
        me = ct.get_position()
        for i in ct.get_nearby_buildings():
            if ct.get_entity_type(i) == EntityType.LAUNCHER and ct.get_team(i) != ct.get_team():
                q = ct.get_position(i)
                if cheb((q.x, q.y), (me.x, me.y)) <= 1:
                    return (q.x, q.y)
        return None

    # ------------------------------------------------------------ A's builder: mine, launcher, home
    def pickup_A(self, ct, r):
        if self.k == 0:
            if self.go(ct, (8, 8)) and ct.can_act() and ct.can_build_mine(Position(*M)):
                i = ct.build_mine(Position(*M))
                say(ct, self.role, "built mine id %s at %s" % (i, M))
                self.k = 1
        elif self.k == 1:
            if self.go(ct, (8, 7)) and ct.can_act() and ct.can_build_launcher(Position(*L)):
                i = ct.build_launcher(Position(*L))
                say(ct, self.role, "built launcher id %s at %s" % (i, L))
                self.k = 2
        else:
            self.go(ct, (4, 4))

    def fresh_A(self, ct, r):
        if self.k == 0:
            if not self.go(ct, (8, 7)):
                return
            p = Position(9, 6)
            u = ct.get_tile_builder_bot_id(p) if ct.is_in_vision(p) else None
            if u is not None and ct.get_team(u) != ct.get_team():
                self.watch += 1
            if self.watch >= 2 and ct.can_act() and ct.can_build_launcher(Position(*L)):
                i = ct.build_launcher(Position(*L))
                say(ct, self.role, "built launcher id %s at %s, B builder on (9,6)" % (i, L))
                self.k = 1

    # ------------------------------------------------------------ B's builder
    def pickup_B(self, ct, r):
        if self.k >= len(VISITS):
            return
        if self.k == 0 and self.stay == 0 and self.seen_l is None:
            p = Position(*L)
            if not ct.is_in_vision(p) or ct.get_tile_building_id(p) is None:
                self.go(ct, (11, 4))      # wait in sight of L until the launcher stands
                return
            self.seen_l = r
            say(ct, self.role, "sees the launcher on %s" % (L,))
        tile, n = VISITS[self.k]
        me = ct.get_position()
        if (me.x, me.y) != tile:
            if not self.go(ct, tile, log=True):
                return
            self.stay = 0
            return              # arrived this round
        self.stay += 1
        if self.stay == 1:
            say(ct, self.role, "stands on %s cheb_to_L=%d hp=%d" % (tile, cheb(tile, L), ct.get_hp()))
        if self.stay >= n:
            self.k += 1
            self.stay = 0

    def fresh_B(self, ct, r):
        me = ct.get_position()
        if not self.stepped and (me.x, me.y) != (9, 6):
            self.go(ct, (9, 6), log=True)
            return
        l = self.launcher_seen(ct)
        if l is not None and self.seen_l is None:
            self.seen_l = r
            say(ct, self.role, "first sees an A launcher on %s next to me on (%d,%d): stays this round" % (l, me.x, me.y))
            return
        if l is not None and not self.stepped and r > self.seen_l:
            self.stepped = True
            res = tryit(ct.move, Direction.EAST)
            q = ct.get_position()
            say(ct, self.role, "step off EAST -> %s; pos=(%d,%d) cheb_to_L=%d (launcher first seen r%d)" % (res, q.x, q.y, cheb((q.x, q.y), L), self.seen_l))
            return
        if self.stepped and r <= self.seen_l + 4:
            say(ct, self.role, "pos=(%d,%d) hp=%d" % (me.x, me.y, ct.get_hp()))

    # ------------------------------------------------------------ A's launcher
    def launcher(self, ct, r):
        if self.first_run is None:
            self.first_run = r
            say(ct, "launcher", "first run r%d cooldown=%d can_act=%s" % (r, ct.get_action_cooldown(), ct.can_act()))
        lp = ct.get_position()
        for i in ct.get_nearby_units():
            if ct.get_entity_type(i) != EntityType.BUILDER_BOT or ct.get_team(i) == ct.get_team():
                continue
            q = ct.get_position(i)
            d = cheb((q.x, q.y), (lp.x, lp.y))
            ce = ct.can_launch(q, Position(*EMPTY_T))
            cm = ct.can_launch(q, Position(*M))
            if PART == "pickup":
                say(ct, "launcher", "sees B bot on (%d,%d) cheb=%d can_launch->%s=%s can_launch->M%s=%s" % (q.x, q.y, d, EMPTY_T, ce, M, cm))
                if (q.x, q.y) == (9, 5) and not self.thrown:
                    self.thrown = True
                    res = tryit(ct.launch, q, Position(*M))
                    mp = Position(*M)
                    u = ct.get_tile_builder_bot_id(mp)
                    say(ct, "launcher", "launch((9,5) -> M%s) -> %s; bot on M after: %s" % (M, res, u))
            else:
                if r <= self.first_run + 3:
                    say(ct, "launcher", "sees B bot on (%d,%d) cheb=%d can_launch->%s=%s" % (q.x, q.y, d, EMPTY_T, ce))
                if d <= 1 and ce and not self.thrown:
                    self.thrown = True
                    res = tryit(ct.launch, q, Position(*EMPTY_T))
                    say(ct, "launcher", "launch((%d,%d) -> %s) -> %s" % (q.x, q.y, EMPTY_T, res))
