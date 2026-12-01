"""V58 + MARK: v54 + rewatch + snatch."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(V58, MARK))


class Player(_Base):
    pass
