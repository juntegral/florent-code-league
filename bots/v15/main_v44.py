"""V44 + MARK: v43 + ring.cover_near."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(V44, MARK))


class Player(_Base):
    pass
