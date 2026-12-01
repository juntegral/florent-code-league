"""v65 diagnostic entry (local only, main.py of a scratch copy of the v60log folder): where a slow unit turn spends its
CPU. V60 + MARK + LOG, with every function of the bot's modules and every method of Builder / CoreUnit / Squad wrapped
to add its inclusive CPU time (ct.get_cpu_time_elapsed(), the engine's clock) and call count to a per-turn table. A turn
>= PROF_US prints `PROFX r=<round> id=<unit> kind=<kind> us=<turn us> top=<name:us/calls ...>` (the 10 largest inclusive
times; nav walks and go_inner that returned None are counted apart as `<name>=None`) on stderr. The wrappers cost CPU themselves (about 1 us a call), so the turn us is larger than without them."""
import sys
import types

from fcode import EntityType

import botcore
from mapid import make_map_player
from params import as_cfg
from entries import *  # noqa: F401,F403

PROF_US = 2500
_S = {"ct": None, "tab": {}}
MODS = ("builder", "core_unit", "dec_line", "dec_strike", "dec_claim", "spikes", "defend", "choke", "lau", "unspike",
        "nav", "mapmem", "world_econ", "world_home", "world_threat", "comms", "answer", "posture", "mines", "turret",
        "race_sched", "eco_sched", "eco_script", "eco_mode", "mapid", "run_dlog")


NONE_TAG = ("nav.walk_cost", "nav._walk", "nav.walk_bfs", "builder.Builder.go_inner")


def _wrap(name, f):
    def w(*a, **k):
        ct = _S["ct"]
        if ct is None:
            return f(*a, **k)
        t0 = ct.get_cpu_time_elapsed()
        v = f(*a, **k)
        e = _S["tab"].setdefault(name + ("=None" if v is None and name in NONE_TAG else ""), [0, 0])
        e[0] += ct.get_cpu_time_elapsed() - t0
        e[1] += 1
        return v
    w.__name__ = getattr(f, "__name__", "w")
    w.__doc__ = getattr(f, "__doc__", None)
    return w


for mn in MODS:
    m = sys.modules.get(mn) or __import__(mn)
    for an, av in list(vars(m).items()):
        if isinstance(av, types.FunctionType) and av.__module__ == mn:
            setattr(m, an, _wrap(mn + "." + an, av))
        elif isinstance(av, type) and av.__module__ == mn:
            for cn, cv in list(vars(av).items()):
                if isinstance(cv, types.FunctionType) and cn not in ("__init__",):
                    setattr(av, cn, _wrap(mn + "." + an + "." + cn, cv))

_Base = make_map_player(botcore.make_player, as_cfg, (V60, MARK, LOG), MAPCFG)


class Player(_Base):
    def run(self, ct):
        _S["ct"] = ct
        _S["tab"] = {}
        super().run(ct)
        us = ct.get_cpu_time_elapsed()
        _S["ct"] = None
        if us >= PROF_US:
            top = sorted(_S["tab"].items(), key=lambda kv: -kv[1][0])[:10]
            print("PROFX r=%d id=%d kind=%s us=%d top=%s" % (
                ct.get_current_round(), ct.get_id(), ct.get_entity_type().value, us,
                " ".join("%s:%d/%d" % (n, v[0], v[1]) for n, v in top)), file=sys.stderr)
