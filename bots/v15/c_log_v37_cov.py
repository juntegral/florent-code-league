"""V34D + {"ring.cover_early": True} + MARK + LOG: v37 ablation copy (one switch), local diagnosis only, never an upload entry."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(V34D, {"ring.cover_early": True}, MARK, LOG))


class Player(_Base):
    pass
