"""Checks of the runtime the doc does not spell out (not a competition bot; never submit).
Prints `LAB ...` lines on stderr. Used by experiments/2026-11-19-env/m13_sandbox.py.
  - is Python state shared between units? (module-level list of Player instances)
  - which round does a bot first run, relative to its spawn round?
  - unit ids (do they repeat for the same --seed, differ for another?)
  - what a time-limit interruption looks like from inside (round 3: an endless loop inside
    `try/except Exception`), and whether the unit runs again the next round
  - a GameError and an out-of-map query are ordinary exceptions; an uncaught exception removes the unit
"""
import sys

from fcode import Controller, Direction, EntityType, Position, Team

INSTANCES = []


def log(ct, msg):
    t = "A" if ct.get_team() == Team.A else "B"
    print(f"LAB r={ct.get_current_round()} {t} {ct.get_entity_type().value} id={ct.get_id()} {msg}", file=sys.stderr)


class Player:
    def __init__(self):
        INSTANCES.append(self)
        self.first = True
        self.in_run = False
        self.spawn_round = {}
        self.n = 0

    def run(self, ct: Controller) -> None:
        r = ct.get_current_round()
        if self.in_run:
            log(ct, "the previous run() did not reach its end")
        self.in_run = True
        if self.first:
            self.first = False
            log(ct, f"first run; Player instances in this module: {len(INSTANCES)}")
        if ct.get_entity_type() == EntityType.CORE:
            if self.n < 3:
                p0 = ct.get_position()
                for dx in (-1, 0, 1, 2):
                    for dy in (-1, 0, 1, 2):
                        p = Position(p0.x + dx, p0.y + dy)
                        if self.n < 3 and 0 <= p.x < ct.get_map_width() and 0 <= p.y < ct.get_map_height() and ct.can_spawn(p):
                            new_id = ct.spawn_builder(p)
                            self.n += 1
                            log(ct, f"spawned bot id={new_id} at {tuple(p)}; unit count {ct.get_unit_count()}; next bot cost {ct.get_builder_bot_cost()}")
                            self.in_run = False
                            return
            if r == 12:
                log(ct, f"unit count at round 12: {ct.get_unit_count()}")
                ct.resign("done")
            self.in_run = False
            return
        if r == 3:
            try:
                x = 0
                while True:
                    x += 1
                    if x % 50000 == 0:
                        log(ct, f"busy loop, cpu_us={ct.get_cpu_time_elapsed()}")
            except Exception as e:
                log(ct, f"caught {type(e).__name__}")
            log(ct, "left the loop normally")
        if r == 5:
            try:
                ct.move(Direction.NORTHEAST)
            except Exception as e:
                log(ct, f"diagonal move raised {type(e).__name__}: {e}")
            try:
                ct.get_tile_env(Position(-1, 0))
            except Exception as e:
                log(ct, f"off-map query raised {type(e).__name__}: {e}")
        if r == 7 and ct.get_id() % 2 == 0:
            log(ct, "raising an uncaught ValueError now")
            raise ValueError("uncaught on purpose")
        if r in (8, 9):
            log(ct, "still running")
        self.in_run = False
