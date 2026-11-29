"""V48 + MARK: v44 + econ.lambda (lam.*, regrow.on, volt.first off)."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(V48, MARK))


class Player(_Base):
    pass
