"""V49NF + MARK: diagnosis copy (v49 without face_multi, rotate_cover)."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(V49NF, MARK))


class Player(_Base):
    pass
