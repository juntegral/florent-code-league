"""V33B + MARK: v33 + raid.spawn_after=(3, 80)."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(V33B, MARK))


class Player(_Base):
    pass
