"""PKG2_NOM1 + MARK + LOG: the counting copy of package 2 with M1 off. Diagnosis only."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(PKG2_NOM1, MARK, LOG))


class Player(_Base):
    pass
