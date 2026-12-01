"""V76H + MARK: v75 + lam.hold_all."""
from botcore import make_player
from mapid import make_map_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_map_player(make_player, as_cfg, (V76H, MARK), MAPCFG)


class Player(_Base):
    pass
