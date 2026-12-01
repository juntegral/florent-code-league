"""V76 + MARK: v75 + lam.hold_all + lam.size (build v85)."""
from botcore import make_player
from mapid import make_map_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_map_player(make_player, as_cfg, (V76, MARK), MAPCFG)


class Player(_Base):
    pass
