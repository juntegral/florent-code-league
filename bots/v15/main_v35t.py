"""V35T + MARK: v34d + the late Ti push (push.*, docs/build-v35t-2026-11-29.md)."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(V35T, MARK))


class Player(_Base):
    pass
