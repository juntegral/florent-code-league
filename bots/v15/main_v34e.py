"""V34E + MARK: v33x + spike.unspike (docs/build-v34e-2026-11-29.md)."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(V34E, MARK))


class Player(_Base):
    pass
