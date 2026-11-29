"""V33T + MARK: V32B + line.relink_fix."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(V33T, MARK))


class Player(_Base):
    pass
