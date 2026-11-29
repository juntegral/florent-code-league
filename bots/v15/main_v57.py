"""V57 + MARK: v56 + map identification (mapid.py) and the per-map override sets (mapcfg.MAPCFG)."""
from botcore import make_player
from mapid import make_map_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_map_player(make_player, as_cfg, (V57, MARK), MAPCFG)


class Player(_Base):
    pass
