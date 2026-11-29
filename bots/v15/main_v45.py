"""V45 + MARK: v44 + turret.rotate."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(V45, MARK))


class Player(_Base):
    pass
