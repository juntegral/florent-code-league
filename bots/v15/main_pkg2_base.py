"""PKG2_BASE + MARK (BASE26 + P5 only): the reference of package 2's identity check 2 (diagnosis, never uploaded)."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(PKG2_BASE, MARK))


class Player(_Base):
    pass
