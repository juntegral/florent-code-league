"""v137 probe main (local diagnosis only, never an upload): the active entry (V75 + MARK) with CoreUnit.spawn wrapped to
print, every round the core has fewer economy builders than its target, why no builder was spawned:
  SPWN r<R> ne=<n_eco> tgt=<target> ti=<stock> cost=<builder cost> keep=<reserve_ti + core_reserve | R*> alarm=<0/1>
       hp=<core hp> gap=<rounds since last spawn> cull=<n> res=<True/False/None>
Copied over main.py of a mkup.py v75 folder (probe.py does it)."""
import core_unit
from botcore import make_player
from mapid import make_map_player
from params import as_cfg
from entries import *  # noqa: F401,F403
import defend

_orig = core_unit.CoreUnit.spawn


def _spawn(self, ct, r, raid=None):
    res = _orig(self, ct, r, raid)
    if raid is None:
        try:
            tgt = self.target_builders(ct, r)
            ne = self.n_eco(ct)
            if ne < tgt or ne < self.n_open:
                bc = self.cfg["bots"]
                keep = bc["reserve_ti"] + defend.core_reserve(self.cfg, self, ct)
                if self.lam_on and self.cfg["lam"]["tier"]:
                    keep = max(bc["reserve_ti"], self.lam.rstar)
                print("SPWN r%d ne=%d tgt=%d ti=%d cost=%d keep=%d alarm=%d hp=%d gap=%d cull=%d res=%s units=%d" % (
                    r, ne, tgt, ct.get_global_resources(), ct.get_builder_bot_cost(), keep, 1 if self.alarm else 0,
                    ct.get_hp(), r - self.last_spawn, len(self.cull), res, ct.get_unit_count()))
        except Exception as e:  # noqa: BLE001
            print("SPWN err", e)
    return res


core_unit.CoreUnit.spawn = _spawn
_Base = make_map_player(make_player, as_cfg, (V75, MARK), MAPCFG)


class Player(_Base):
    pass
