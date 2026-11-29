"""V53 + MARK: v50 + lam.rush_volt (docs/build-v53-2026-11-29.md)."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(V53, MARK))


class Player(_Base):
    pass
