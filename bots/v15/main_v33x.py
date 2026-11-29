"""V33X + MARK: v32b + raid.pass (C2) + raid.again 300 (re-named roam raiders) + raid.order ring."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(V33X, MARK))


class Player(_Base):
    pass
