"""v16 entry (docs/build-v16-2026-12-02.md): a new decision layer for unseen maps. One Player per unit."""
import sys

from fcode import EntityType

import builder
import core
import turret


class Player:
    def __init__(self):
        self.unit = None
        self.kind = None
        self.errors = 0

    def run(self, ct):
        try:
            if self.kind is None:
                et = ct.get_entity_type()
                if et == EntityType.CORE:
                    self.unit = core.Core(ct)
                    self.kind = "core"
                elif et == EntityType.BUILDER_BOT:
                    self.unit = builder.Builder(ct)
                    self.kind = "builder"
                else:
                    self.kind = "turret"
            if self.kind == "turret":
                turret.turn(ct)
            else:
                self.unit.turn(ct)
        except Exception as e:
            self.errors += 1
            if self.errors <= 5:
                tb = e.__traceback__
                where = ""
                while tb is not None:
                    where = "%s:%d" % (tb.tb_frame.f_code.co_filename.split("/")[-1], tb.tb_lineno)
                    tb = tb.tb_next
                sys.stderr.write("V16ERR %s %s %s\n" % (type(e).__name__, str(e)[:120], where))
            if self.unit is not None and hasattr(self.unit, "job"):
                self.unit.job = None
                self.unit.djob = None
