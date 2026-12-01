"""V59 + MARK: v58 + push.busy + race.pit_explore."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(V59, MARK))


class Player(_Base):
    pass
