"""V33 + MARK: v32b + raid.pick=spawn + raid.order=ring + raid.sd=190."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(V33, MARK))


class Player(_Base):
    pass
