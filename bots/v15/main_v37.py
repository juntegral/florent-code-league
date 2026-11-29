"""V37 + MARK: v34d + defense.sen_face + ring.cover_early (docs/build-v37-2026-11-29.md)."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(V37, MARK))


class Player(_Base):
    pass
