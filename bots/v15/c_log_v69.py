"""V69 + MARK + LOG: the local counting copy of main_v69.py (never uploaded): the V3 summary lines (errors, CPU) on stderr."""
from botcore import make_player
from mapid import make_map_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_map_player(make_player, as_cfg, (V69, MARK, LOG), MAPCFG)


class Player(_Base):
    pass
