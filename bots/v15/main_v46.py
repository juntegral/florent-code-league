"""V46 + MARK: v44 + econ.regrow (regrow.on)."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(V46, MARK))


class Player(_Base):
    pass
