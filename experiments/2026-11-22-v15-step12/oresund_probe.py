"""Scratch-only entry (copied into the scratch v15 copy by checks, never uploaded): SHIP3 with every call of the scripted
economy path counted on stderr (review F7: does oresund run the plans?). Prints `PROBE <function> <calls>` at round 999."""
import sys

import builder
import core_unit
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_N = {}


def _wrap(cls, name):
    f = getattr(cls, name)

    def g(self, *a, **k):
        _N[name] = _N.get(name, 0) + 1
        return f(self, *a, **k)
    setattr(cls, name, g)


for _c, _n in ((core_unit.CoreUnit, "check_script"), (core_unit.CoreUnit, "sched_spawn"), (builder.Builder, "sched_turn"),
               (builder.Builder, "v4eco")):
    _wrap(_c, _n)
_Base = make_player(as_cfg(SHIP))


class Player(_Base):
    def run(self, ct):
        _Base.run(self, ct)
        if ct.get_current_round() == 999:
            print("PROBE %s %s %s" % (ct.get_id(), self.kind, sorted(_N.items())), file=sys.stderr)
