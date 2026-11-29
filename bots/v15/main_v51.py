"""V51 + MARK: v50 + econ.rewatch (docs/build-v51-2026-11-29.md)."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(V51, MARK))


class Player(_Base):
    pass
