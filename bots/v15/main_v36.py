"""V36 + MARK: v34d + bots.lean 3 (the lean builder policy, docs/build-v36-2026-11-29.md)."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(V36, MARK))


class Player(_Base):
    pass
