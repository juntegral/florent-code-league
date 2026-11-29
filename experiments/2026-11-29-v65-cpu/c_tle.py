"""v65 diagnostic entry (local only, main.py of a scratch copy of the v60log folder): what the engine does to a turn that
passes --tle. V60 + MARK + LOG; on round 3 the core busy-loops after its normal turn until get_cpu_time_elapsed() passes
15000 us (the engine refuses `BaseException` and `finally` in source), recording
the last us it saw in a module dict, and prints `TLEX` lines on stderr: what was raised (type, us when raised) or that the
loop ended by itself; the next core turn prints `TLEX next r=.. in_run_flag=..` (did the engine cut the turn?)."""
import sys

from fcode import EntityType

from botcore import make_player
from mapid import make_map_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_map_player(make_player, as_cfg, (V60, MARK, LOG), MAPCFG)
_S = {"looped": False, "done": False}


class Player(_Base):
    def run(self, ct):
        r = ct.get_current_round()
        core = ct.get_entity_type() == EntityType.CORE
        if core and _S["looped"] and not _S["done"]:
            _S["done"] = True
            print("TLEX next r=%d ended=%s last_us=%s interrupted=%s" % (r, _S.get("ended"), _S.get("last_us"),
                                                                     getattr(self, "interrupted", "?")), file=sys.stderr)
        super().run(ct)
        if core and r == 3:
            _S["looped"] = True
            n = 0
            try:
                while ct.get_cpu_time_elapsed() < 15000:
                    n += 1
                    _S["last_us"] = ct.get_cpu_time_elapsed()
                _S["ended"] = True
                print("TLEX loop ended by itself us=%d n=%d" % (ct.get_cpu_time_elapsed(), n), file=sys.stderr)
            except Exception as e:
                print("TLEX raised Exception %s %r us=%d n=%d" % (type(e).__name__, str(e)[:80], ct.get_cpu_time_elapsed(),
                                                                 n), file=sys.stderr)
