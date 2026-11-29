"""V50 + MARK: v48 + v49 switches."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(V50, MARK))


class Player(_Base):
    pass
