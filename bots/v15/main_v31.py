"""V31 + MARK (v31): v30 + C1 raid.off + K1 ring.cover=mine_any + K2 line.relink=core."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(V31, MARK))


class Player(_Base):
    pass
