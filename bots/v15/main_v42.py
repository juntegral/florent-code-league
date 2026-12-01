"""V42 + MARK: v39 + ring.cover_band 4 + defense.bank 100."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(V42, MARK))


class Player(_Base):
    pass
