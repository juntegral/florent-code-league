"""PKG2_BASE + MARK + LOG: the counting copy of the package-2 reference (P5 only). Diagnosis only."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(PKG2_BASE, MARK, LOG))


class Player(_Base):
    pass
