"""V60 + MARK: v59 + map identification and per-map overrides (mapcfg.MAPCFG)."""
from botcore import make_player
from mapid import make_map_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_map_player(make_player, as_cfg, (V60, MARK), MAPCFG)


class Player(_Base):
    pass
