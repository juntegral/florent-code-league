"""CLXT + MARK + LOG: the local Clankers proxy (docs/build-v69-anticlankers-2026-11-30.md). Test opponent only, never an upload.
Clankers (#4) builds no sentinel or gunner in 134/134 decoded top games, heals its core, and spikes beside the enemy's first
harvester / lines at r11-45 (docs/build-v68-fano-tjorn-lofoten-2026-11-30.md 1). Here: v65's economy and map openings
(MAPCFG; on gotland the race.sched order is Clankers' own), CUTT's spawned raider that spikes my lines nearest my core,
no squad departure, and a controller whose sentinel / gunner builds are refused (can_build_* False, build_* a no-op)."""
from fcode import EntityType
from botcore import make_player
from mapid import make_map_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_map_player(make_player, as_cfg, (CLXT, MARK, LOG), MAPCFG)
_NO = (EntityType.SENTINEL, EntityType.GUNNER)


class _NoTurret:
    __slots__ = ("_c",)

    def __init__(self, c):
        self._c = c

    def __getattr__(self, n):
        return getattr(self._c, n)

    def can_build_sentinel(self, *a, **k):
        return False

    def can_build_gunner(self, *a, **k):
        return False

    def build_sentinel(self, *a, **k):
        return None

    def build_gunner(self, *a, **k):
        return None

    def can_build(self, et, *a, **k):
        return False if et in _NO else self._c.can_build(et, *a, **k)

    def build(self, et, *a, **k):
        return None if et in _NO else self._c.build(et, *a, **k)


class Player(_Base):
    def run(self, ct):
        return _Base.run(self, _NoTurret(ct))
