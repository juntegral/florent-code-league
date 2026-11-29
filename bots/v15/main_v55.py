"""V55 + MARK: v54 with the late stock spend-down (push.busy) and the economy-map exploration on my side of the pit (race.pit_explore)."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(V55, MARK))


class Player(_Base):
    pass
