"""V47 + MARK: v44 + core-entrance siege (raid.order entrance, siege.keep)."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(V47, MARK))


class Player(_Base):
    pass
