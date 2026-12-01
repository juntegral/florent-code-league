"""V35B + MARK: v34d + defense.heal_hold (Ti for the rush answer before core top-up heals)."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(V35B, MARK))


class Player(_Base):
    pass
