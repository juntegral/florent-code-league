"""V38 + MARK: v35t + defense.sen_face + ring.cover_early (docs/decisions.md 2026-11-29 v38)."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(V38, MARK))


class Player(_Base):
    pass
