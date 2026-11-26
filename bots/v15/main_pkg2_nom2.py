"""PKG2_NOM2 + MARK (package 2 with M2 off = base26 + P5 + M1): the (ㄱ) arm (diagnosis, never uploaded)."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(PKG2_NOM2, MARK))


class Player(_Base):
    pass
