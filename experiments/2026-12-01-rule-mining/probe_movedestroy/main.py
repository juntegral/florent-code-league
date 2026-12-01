"""Probe P-RM1 (docs/rule-mining-2026-12-01.md): can a Builder Bot destroy() an allied building in the same round
after a successful move(), and several in one round? (doc:1038-1046 says destroy uses no action cooldown;
doc:991 says a move blocks an action for the round.) Team A only; team B idles. Prints RM1 lines on stderr."""
import sys
from fcode import Controller, EntityType, Direction

CARD = (Direction.NORTH, Direction.EAST, Direction.SOUTH, Direction.WEST)


def perp(d):
    return (Direction.EAST, Direction.WEST) if d in (Direction.NORTH, Direction.SOUTH) else (Direction.NORTH, Direction.SOUTH)


def opp(d):
    return {Direction.NORTH: Direction.SOUTH, Direction.SOUTH: Direction.NORTH,
            Direction.EAST: Direction.WEST, Direction.WEST: Direction.EAST}[d]


class Player:
    def __init__(self):
        self.step = 0
        self.spawned = False
        self.plan = None

    def log(self, ct, msg):
        print(f"RM1 r{ct.get_current_round()} {msg}", file=sys.stderr)

    def run(self, ct: Controller) -> None:
        et = ct.get_entity_type()
        if ct.get_team().name != 'A':
            return
        if et == EntityType.CORE:
            if not self.spawned:
                for p in ct.get_nearby_tiles(dist_sq=2):
                    if ct.can_spawn(p):
                        ct.spawn_builder(p); self.spawned = True; break
            return
        if et != EntityType.BUILDER_BOT:
            return
        P = ct.get_position()
        if self.plan is None:
            # choose d1 (first conveyor), d2 (step aside), both empty, and P+d2+d1 empty
            for d1 in CARD:
                for d2 in perp(d1):
                    a, b = P.add(d1), P.add(d2)
                    c = b.add(d1)
                    try:
                        ok = ct.is_tile_empty(a) and ct.is_tile_empty(b) and ct.is_tile_passable(b) and ct.is_tile_empty(c)
                    except Exception:
                        ok = False
                    if ok:
                        self.plan = (P, d1, d2); break
                if self.plan:
                    break
            if not self.plan:
                self.log(ct, 'no plan'); return
        P0, d1, d2 = self.plan
        s = self.step
        if s == 0 and ct.can_build_conveyor(P0.add(d1), d1):
            ct.build_conveyor(P0.add(d1), d1); self.log(ct, f'built conveyor {P0.add(d1)} scale {ct.get_scale_percent()}'); self.step = 1
        elif s == 1 and ct.can_move(d2):
            ct.move(d2); self.step = 2
        elif s == 2 and ct.can_build_conveyor(P0.add(d2).add(d1), d1):
            ct.build_conveyor(P0.add(d2).add(d1), d1); self.log(ct, f'built conveyor {P0.add(d2).add(d1)} scale {ct.get_scale_percent()}'); self.step = 3
        elif s == 3 and ct.can_move(opp(d2)):
            ct.move(opp(d2))
            t = P0.add(d1)
            cd = ct.can_destroy(t)
            self.log(ct, f'after move: can_destroy({t})={cd} can_act={ct.can_act()} scale={ct.get_scale_percent()}')
            if cd:
                try:
                    ct.destroy(t)
                    self.log(ct, f'destroy after move OK; scale now {ct.get_scale_percent()} can_build_barrier(other)={ct.can_build_barrier(P0.add(opp(d1)))}')
                except Exception as ex:
                    self.log(ct, f'destroy after move RAISED {ex!r}')
            self.step = 4
        elif s == 4:
            self.log(ct, f'next round: scale {ct.get_scale_percent()} building at {P0.add(d1)} = {ct.get_tile_building_id(P0.add(d1))}')
            self.step = 5
