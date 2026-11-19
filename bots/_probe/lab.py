"""Rule-check scripts (not a competition bot; never submit). Each unit follows a fixed list of
steps on maps/dev/dev_open12.map26 and prints what it observes as `LAB ...` lines on stderr.
Scenario is chosen by the environment variable LAB (chain | steal | misc). Used by
experiments/2026-11-19-env/m5_rules.py, which states what each scenario is meant to settle.

Roles: the core spawns one bot per round and writes the spawn index to store slot 15; a bot
first runs the round after it is spawned and reads its index there (units share no Python state).
"""
import os
import sys

from fcode import Controller, Direction, EntityType, GameError, Position, Team

LAB = os.environ.get("LAB", "chain")
N, E, S, W = Direction.NORTH, Direction.EAST, Direction.SOUTH, Direction.WEST
CARD = (N, E, S, W)


def P(x, y):
    return Position(x, y)


# step lists per (scenario, team, spawn index)
SCRIPTS = {
    ("chain", "A", 0): [("go", P(1, 5)), ("harv", P(1, 6)), ("go", P(1, 4)), ("conv", P(1, 5), N),
                        ("go", P(1, 3)), ("conv", P(1, 4), N), ("go", P(1, 2)), ("conv", P(1, 3), E),
                        ("idle",)],
    # A1 walks to the west side of B's core and hits it from round 60 to 249
    ("chain", "A", 1): [("go", P(7, 8)), ("attack", P(8, 8), 60, 250), ("idle",)],
    # B0: same chain mirrored, then a barrier on a second side of its harvester
    ("chain", "B", 0): [("go", P(10, 6)), ("harv", P(10, 5)), ("go", P(10, 7)), ("conv", P(10, 6), S),
                        ("go", P(10, 8)), ("conv", P(10, 7), S), ("go", P(10, 9)), ("conv", P(10, 8), W),
                        ("wait", 200), ("go", P(11, 9)), ("go", P(11, 6)), ("barrier", P(11, 5)), ("idle",)],
    # B1 stands north of its core and heals it from round 150
    ("chain", "B", 1): [("go", P(8, 7)), ("heal", P(8, 8), 150, 250), ("idle",)],
    # steal: B builds the chain; A0 puts its own conveyor on the west side of B's harvester
    ("steal", "B", 0): [("go", P(10, 6)), ("harv", P(10, 5)), ("go", P(10, 7)), ("conv", P(10, 6), S),
                        ("go", P(10, 8)), ("conv", P(10, 7), S), ("go", P(10, 9)), ("conv", P(10, 8), W),
                        ("idle",)],
    ("steal", "A", 0): [("go", P(9, 4)), ("wait", 100), ("conv", P(9, 5), W), ("watch", P(9, 5), 160),
                        ("destroy", P(9, 5)), ("wait", 200), ("go", P(10, 4)), ("attack", P(10, 5), 200, 260),
                        ("idle",)],
    # A1 stands on B's conveyor (10,7) and reports; then hits the conveyor at (10,8) from (10,7)
    ("steal", "A", 1): [("wait", 270), ("go", P(11, 7)), ("go", P(10, 7)), ("attack", P(10, 8), 270, 330),
                        ("idle",)],
    # misc: barrier on an ore tile, mine on an empty tile / on a conveyor, same-round writes to one
    # store slot, u32 bound, own core tile passable?; B1 walks onto A's mine at (5,4)
    ("misc", "A", 0): [("go", P(6, 2)), ("probe_barrier_on_ore", P(6, 1)), ("wait", 20), ("store", 14, 111),
                       ("wait", 22), ("store_bounds",), ("idle",)],
    ("misc", "A", 1): [("go", P(4, 4)), ("mine", P(5, 4)), ("conv", P(4, 5), N), ("probe_mine_on_conv", P(4, 5)),
                       ("probe_core_passable",), ("wait", 20), ("store", 14, 222), ("watch_tile", P(5, 4), 80), ("idle",)],
    ("misc", "B", 0): [("wait", 30), ("go", P(5, 4)), ("say", "B0 reached (5,4) alive"), ("idle",)],
}
N_BOTS = {"chain": 2, "steal": 2, "misc": 2}
VERBOSE_WINDOWS = ((0, 40), (148, 172), (198, 222))


def log(ct, msg):
    t = "A" if ct.get_team() == Team.A else "B"
    print(f"LAB r={ct.get_current_round()} {t} {ct.get_entity_type().value} {msg}", file=sys.stderr)


class Player:
    def __init__(self):
        self.spawned = 0
        self.steps = None
        self.i = 0
        self.last_ti = None
        self.units = 1

    def run(self, ct: Controller) -> None:
        try:
            if ct.get_entity_type() == EntityType.CORE:
                self.core(ct)
            elif ct.get_entity_type() == EntityType.BUILDER_BOT:
                self.bot(ct)
        except GameError as e:
            log(ct, f"GameError {e}")

    def core(self, ct):
        r = ct.get_current_round()
        ti = ct.get_global_resources()
        if self.last_ti is not None and ti != self.last_ti and any(a <= r < b for a, b in VERBOSE_WINDOWS):
            log(ct, f"Ti {self.last_ti} -> {ti} ({ti - self.last_ti:+d}) hp={ct.get_hp()}")
        if r % 100 == 0 or r == 999:
            log(ct, f"Ti={ti} hp={ct.get_hp()} pos={ct.get_position()} scale={ct.get_scale_percent()} units={ct.get_unit_count()}")
        if LAB == "misc" and r in (21, 22, 23, 24):
            log(ct, f"store[14]={ct.read_store(14)} store[13]={ct.read_store(13)}")
        if LAB == "misc" and self.units != ct.get_unit_count():
            log(ct, f"unit count {self.units} -> {ct.get_unit_count()}")
            self.units = ct.get_unit_count()
        if self.spawned < N_BOTS[LAB]:
            for p in ct.get_nearby_tiles(2):
                if ct.can_spawn(p):
                    ct.write_store(15, self.spawned)
                    ct.spawn_builder(p)
                    self.spawned += 1
                    break
        self.last_ti = ct.get_global_resources()

    def bot(self, ct):
        r = ct.get_current_round()
        t = "A" if ct.get_team() == Team.A else "B"
        if self.steps is None:
            idx = ct.read_store(15)
            self.steps = SCRIPTS.get((LAB, t, idx), [("idle",)])
            log(ct, f"first run, spawn index {idx}, pos {ct.get_position()}, steps {len(self.steps)}")
        for _ in range(4):  # several bookkeeping steps may complete in one round
            st = self.steps[self.i]
            kind = st[0]
            pos = ct.get_position()
            if kind == "idle":
                return
            if kind == "wait":
                if r < st[1]:
                    return
                self.i += 1
                continue
            if kind == "go":
                if pos == st[1]:
                    self.i += 1
                    continue
                self.step_to(ct, st[1])
                return
            if kind == "harv":
                if ct.can_build_harvester(st[1]):
                    cost = ct.get_harvester_cost()
                    ct.build_harvester(st[1])
                    log(ct, f"built harvester at {tuple(st[1])} cost {cost} scale now {ct.get_scale_percent()}")
                    self.i += 1
                return
            if kind == "conv":
                if ct.can_build_conveyor(st[1], st[2]):
                    cost = ct.get_conveyor_cost()
                    ct.build_conveyor(st[1], st[2])
                    log(ct, f"built conveyor at {tuple(st[1])} facing {st[2].name} cost {cost}")
                    self.i += 1
                return
            if kind == "say":
                log(ct, st[1])
                self.i += 1
                continue
            if kind == "probe_barrier_on_ore":
                ok = ct.can_build_barrier(st[1])
                log(ct, f"can_build_barrier on ore tile {tuple(st[1])} env={ct.get_tile_env(st[1]).name}: {ok}")
                if ok:
                    ct.build_barrier(st[1])
                    log(ct, f"built barrier on ore; can_build_harvester there now: {ct.can_build_harvester(st[1])}")
                self.i += 1
                return
            if kind == "mine":
                if ct.can_build_mine(st[1]):
                    cost = ct.get_mine_cost()
                    ct.build_mine(st[1])
                    log(ct, f"built mine at {tuple(st[1])} cost {cost}")
                    self.i += 1
                return
            if kind == "probe_mine_on_conv":
                log(ct, f"can_build_mine on own conveyor tile {tuple(st[1])}: {ct.can_build_mine(st[1])}")
                self.i += 1
                continue
            if kind == "probe_core_passable":
                cp = P(2, 2)
                log(ct, f"own core tile (2,2): in_vision={ct.is_in_vision(cp)} is_tile_passable={ct.is_tile_passable(cp)} "
                        f"is_tile_empty={ct.is_tile_empty(cp)}")
                self.i += 1
                continue
            if kind == "store":
                ct.write_store(st[1], st[2])
                log(ct, f"write_store({st[1]}, {st[2]})")
                self.i += 1
                return
            if kind == "store_bounds":
                for val in (2 ** 32 - 1, 2 ** 32, -1):
                    try:
                        ct.write_store(13, val)
                        log(ct, f"write_store(13, {val}) accepted")
                    except Exception as e:
                        log(ct, f"write_store(13, {val}) raised {type(e).__name__}: {e}")
                self.i += 1
                return
            if kind == "watch_tile":
                _, tgt, r1 = st
                if r % 5 == 0:
                    log(ct, f"own mine tile {tuple(tgt)} building_id={ct.get_tile_building_id(tgt)} bot_there={ct.get_tile_builder_bot_id(tgt)}")
                if r >= r1:
                    self.i += 1
                    continue
                return
            if kind == "barrier":
                if ct.can_build_barrier(st[1]):
                    ct.build_barrier(st[1])
                    log(ct, f"built barrier at {tuple(st[1])}")
                    self.i += 1
                return
            if kind == "attack":
                _, tgt, r0, r1 = st
                if r >= r1:
                    self.i += 1
                    continue
                if r < r0:
                    return
                bid = ct.get_tile_building_id(tgt)
                if bid is None:
                    log(ct, f"attack target {tuple(tgt)} has no building (destroyed?)")
                    self.i += 1
                    continue
                hp0 = ct.get_hp(bid)
                ok = ct.can_fire(tgt)
                ti0 = ct.get_global_resources()
                if ok:
                    ct.fire(tgt)
                if (r - r0) % 10 == 0 or not ok:
                    left = ct.get_tile_building_id(tgt)
                    hp1 = ct.get_hp(left) if left is not None else None
                    log(ct, f"attack {tuple(tgt)} type={ct.get_entity_type(bid).value} can_fire={ok} "
                            f"hp {hp0}->{hp1} Ti {ti0}->{ct.get_global_resources()} standing_on_building="
                            f"{ct.get_tile_building_id(pos)}")
                return
            if kind == "heal":
                _, tgt, r0, r1 = st
                if r >= r1:
                    self.i += 1
                    continue
                if r < r0:
                    return
                bid = ct.get_tile_building_id(tgt)
                hp0 = ct.get_hp(bid)
                ok = ct.can_heal(tgt)
                ti0 = ct.get_global_resources()
                if ok:
                    ct.heal(tgt)
                if (r - r0) % 10 == 0:
                    log(ct, f"heal {tuple(tgt)} can_heal={ok} hp {hp0}->{ct.get_hp(bid)} Ti {ti0}->{ct.get_global_resources()}")
                return
            if kind == "watch":
                _, tgt, r1 = st
                bid = ct.get_tile_building_id(tgt)
                log(ct, f"watch own conveyor {tuple(tgt)} stored={ct.get_stored_resource(bid)} Ti={ct.get_global_resources()}")
                if r >= r1:
                    self.i += 1
                    continue
                return
            if kind == "destroy":
                ti0 = ct.get_global_resources()
                bid = ct.get_tile_building_id(st[1])
                stored = ct.get_stored_resource(bid) if bid is not None else None
                if ct.can_destroy(st[1]):
                    ct.destroy(st[1])
                log(ct, f"destroy own conveyor {tuple(st[1])} stored={stored} Ti {ti0}->{ct.get_global_resources()}")
                self.i += 1
                continue

    def step_to(self, ct, target):
        pos = ct.get_position()
        d = pos.cardinal_direction_to(target)
        order = [d] + [c for c in CARD if c not in (d, d.opposite())] + [d.opposite()]
        for c in order:
            if ct.can_move(c):
                ct.move(c)
                return
