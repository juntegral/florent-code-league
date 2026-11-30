"""Player skeleton: kind dispatch, exception guard, optional CPU/error summary on stderr."""
import json
import sys

from fcode import EntityType, Team

import builder
import core_unit
import race_sched
import throwraid
import turret


def make_player(cfg):
    report = cfg["debug"]["report"]

    def _fallback(ct, adopt=None):
        """The normal unit for a race unit that leaves its order (race_sched.py); with race.adopt (adopt not None) it
        takes over what the order made (CoreUnit.adopt, Builder.adopt)."""
        if ct.get_entity_type() == EntityType.CORE:
            u = core_unit.CoreUnit(ct, cfg)
        else:
            u = builder.Builder(ct, cfg)
        if adopt is not None:
            u.adopt(ct, adopt)
        return u

    class Player:
        def __init__(self):
            self.unit = None
            self.kind = None
            self.errors = 0
            self.n = 0
            self.sum_us = 0
            self.max_us = 0
            self.max_r = -1
            self.over5 = 0
            self.over8 = 0
            self.over10 = 0
            self.interrupted = 0
            self.in_run = False
            self.last_err = ""

        def run(self, ct):
            if self.in_run:
                self.interrupted += 1
            self.in_run = True
            try:
                self.turn(ct)
            except Exception as e:
                self.errors += 1
                tb = e.__traceback__
                line = tb.tb_lineno if tb is not None else 0
                while tb is not None and tb.tb_next is not None:
                    tb = tb.tb_next
                    line = tb.tb_lineno
                self.last_err = type(e).__name__ + ":" + str(e)[:80] + "@" + str(line)
                if self.unit is not None and hasattr(self.unit, "reset_soft"):
                    self.unit.reset_soft()
                if report and self.errors <= 3:
                    print("V3ERR " + self.last_err, file=sys.stderr)
            if report:
                self.account(ct)
            self.in_run = False

        def account(self, ct):
            us = ct.get_cpu_time_elapsed()
            self.n += 1
            self.sum_us += us
            if us > self.max_us:
                self.max_us = us
                self.max_r = ct.get_current_round()
            if us > 5000:
                self.over5 += 1
            if us > 8000:
                self.over8 += 1
            if us > 10000:
                self.over10 += 1
            r = ct.get_current_round()
            if r % 100 == 99 or r >= 999:
                print("V3 " + json.dumps({
                    "team": "A" if ct.get_team() == Team.A else "B", "id": ct.get_id(),
                    "type": ct.get_entity_type().value, "round": r, "n": self.n,
                    "sum_us": self.sum_us, "max_us": self.max_us, "max_r": self.max_r, "over5": self.over5,
                    "over8": self.over8, "over10": self.over10, "interrupted": self.interrupted,
                    "errors": self.errors, "last_err": self.last_err,
                    "mines_found": getattr(self.unit, "n_mines", 0),
                    "stats": getattr(self.unit, "stats", None)}), file=sys.stderr)

        def turn(self, ct):
            if self.kind is None:
                et = ct.get_entity_type()
                race = race_sched.make_unit(ct, cfg, _fallback)
                thr = throwraid.make_unit(ct, cfg) if race is None else None
                if thr is not None:
                    self.unit = thr      # throw.raid (v67): a raider born on a scheduled round, or my launcher on L
                    self.kind = "throw"
                elif race is not None:
                    self.unit = race
                    self.kind = "race"
                elif et == EntityType.CORE:
                    self.unit = core_unit.CoreUnit(ct, cfg)
                    if cfg["throw"]["raid"]:
                        self.unit = throwraid.CoreHook(self.unit, ct, cfg)   # throw.raid (v67): the raider spawns
                    self.kind = "core"
                elif et == EntityType.BUILDER_BOT:
                    self.unit = builder.Builder(ct, cfg)
                    self.kind = "builder"
                else:
                    self.unit = turret.TurretState()
                    self.kind = "turret"
            if self.kind == "turret":
                turret.turret_turn(ct, self.unit, cfg)
            else:
                self.unit.turn(ct)

    return Player
