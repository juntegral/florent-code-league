"""PKG2_NOM2 + MARK + LOG: the counting copy of package 2 with M2 off (the (ㄱ) arm). Diagnosis only."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(PKG2_NOM2, MARK, LOG))


class Player(_Base):
    pass
