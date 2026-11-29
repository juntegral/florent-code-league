"""V40 + MARK: v39 + ring.cover_band 4 (docs/build-v40-2026-11-29.md)."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(V40, MARK))


class Player(_Base):
    pass
