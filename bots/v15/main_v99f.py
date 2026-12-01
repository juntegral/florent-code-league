"""V99F + MARK: v99 + unspike.radius 8 (fast clear) (docs/build-v99-reactive-mines-2026-12-01.md)."""
from botcore import make_player
from mapid import make_map_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_map_player(make_player, as_cfg, (V99F, MARK), MAPCFG)


class Player(_Base):
    pass
