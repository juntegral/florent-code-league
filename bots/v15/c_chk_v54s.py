"""V54 + MARK: v50 with early Voltium."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(V54S, MARK))


class Player(_Base):
    pass
