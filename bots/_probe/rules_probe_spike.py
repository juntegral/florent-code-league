"""Rule probe (never submit): hidden-mine sensing, sentinel/gunner patterns, heal on full hp.
Map dev_open12. Team A lays a mine at M=(6,6) from (5,6). Team B walks to (7,6) and prints what it senses at M,
tries to attack it, then tries to build on it, then steps on it. Lines start with RP on stderr."""
import sys
from fcode import Direction, EntityType, GameError, Position, Team

M = Position(6, 6)
MODE = "spike"

def say(ct, *a):
    print("RP", ct.get_current_round(), ct.get_team(), *a, file=sys.stderr)

class Player:
    def __init__(self):
        self.spawned = False
        self.stage = 0
        self.t0 = None

    def run(self, ct):
        try:
            et = ct.get_entity_type()
            if et == EntityType.CORE:
                if not self.spawned:
                    best = None
                    for t in ct.get_nearby_tiles(2):
                        if ct.can_spawn(t) and (best is None or t.distance_squared(M) < best.distance_squared(M)):
                            best = t
                    if best is not None:
                        ct.spawn_builder(best); self.spawned = True
                    say(ct, "core", ct.get_position(), "can_heal-any", "pit", ct.get_pit())
            elif et == EntityType.BUILDER_BOT:
                if MODE == "spike" and ct.get_team() == Team.B:
                    self.builder_spike(ct)
                else:
                    self.builder(ct)
            elif et == EntityType.SPIKE:
                r = ct.get_current_round()
                if r >= 20 and r <= 30:
                    say(ct, "spike can_fire(M)", ct.can_fire(M), "can_fire(own tile)", ct.can_fire(ct.get_position()))
                    if ct.can_fire(M):
                        ct.fire(M); say(ct, "spike fired at M")
        except GameError as e:
            say(ct, "GameError", e)

    def builder_spike(self, ct):
        r = ct.get_current_round()
        if self.stage == 0:
            if self.goto(ct, Position(7, 6)):
                self.stage = 1
            return
        if r < 16:
            return
        if self.stage == 1:
            sp = Position(7, 5)
            if ct.can_build_spike(sp):
                ct.build_spike(sp); say(ct, "spike built at", sp); self.stage = 2
            return
        if r in (19, 22, 26, 31):
            say(ct, "mine tile: can_barrier", ct.can_build_barrier(M), "can_fire", ct.can_fire(M))

    def goto(self, ct, goal):
        pos = ct.get_position()
        if pos == goal:
            return True
        d = pos.cardinal_direction_to(goal)
        for dd in (d, Direction.NORTH, Direction.EAST, Direction.SOUTH, Direction.WEST):
            if dd != Direction.CENTRE and ct.can_move(dd) and pos.add(dd) != M:
                ct.move(dd); break
        return False

    def builder(self, ct):
        r = ct.get_current_round()
        pos = ct.get_position()
        if ct.get_team() == Team.A:
            if self.stage == 0:
                if r == 1:
                    for d in (Direction.NORTH, Direction.EAST, Direction.SOUTH, Direction.WEST):
                        q = pos.add(d)
                        try:
                            say(ct, "can_heal(core-side tile)", q, ct.can_heal(q))
                        except GameError as e:
                            say(ct, "heal err", e)
                    for d in (Direction.NORTH, Direction.NORTHEAST, Direction.EAST):
                        say(ct, "sentinel tiles", d, [(t.x - pos.x, t.y - pos.y) for t in ct.get_attackable_tiles_from(pos, d, EntityType.SENTINEL)])
                        say(ct, "gunner tiles", d, [(t.x - pos.x, t.y - pos.y) for t in ct.get_attackable_tiles_from(pos, d, EntityType.GUNNER)])
                    say(ct, "launcher tiles n", len(ct.get_attackable_tiles_from(pos, Direction.NORTH, EntityType.LAUNCHER)))
                if self.goto(ct, Position(5, 6)):
                    self.stage = 1
            elif self.stage == 1:
                if ct.can_build_mine(M):
                    ct.build_mine(M); say(ct, "mine laid"); self.stage = 2
            return
        # team B
        if self.stage == 0:
            if self.goto(ct, Position(7, 6)):
                self.stage = 1; self.t0 = r
            return
        if r < 16:
            return
        def senses():
            out = {}
            out["empty"] = ct.is_tile_empty(M); out["passable"] = ct.is_tile_passable(M)
            out["bid"] = ct.get_tile_building_id(M); out["can_move_W"] = ct.can_move(Direction.WEST)
            for nm in ("barrier", "mine", "launcher", "spike"):
                out["can_" + nm] = getattr(ct, "can_build_" + nm)(M)
            out["can_conv"] = ct.can_build_conveyor(M, Direction.NORTH)
            out["can_sentinel"] = ct.can_build_sentinel(M, Direction.NORTH)
            out["can_fire"] = ct.can_fire(M)
            out["ti"] = ct.get_global_resources()
            return out
        if self.stage == 1:
            say(ct, "senses at mine tile", senses())
            other = Position(7, 5)
            say(ct, "control tile can_barrier", ct.can_build_barrier(other), "can_fire", ct.can_fire(other))
            self.stage = 2; return
        if self.stage == 2:
            if ct.can_fire(M):
                ct.fire(M); say(ct, "attacked mine tile"); return
            say(ct, "cannot attack; try build barrier on it")
            try:
                ct.build_barrier(M); say(ct, "BUILT barrier on mine tile")
            except GameError as e:
                say(ct, "build err:", e)
            self.stage = 3; return
        if self.stage == 3:
            say(ct, "after: ", senses())
            if ct.can_move(Direction.WEST):
                say(ct, "stepping on M"); ct.move(Direction.WEST); say(ct, "survived step, hp", ct.get_hp())
            self.stage = 4
