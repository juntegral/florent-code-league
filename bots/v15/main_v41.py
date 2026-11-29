"""V41 + MARK: v39 + defense.bank 100 (docs/build-v41-2026-11-29.md)."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(V41, MARK))


class Player(_Base):
    pass
