"""V52 + MARK: v50 + raid.ferry + lau.snatch."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(V52, MARK))


class Player(_Base):
    pass
