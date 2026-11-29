"""V49 + MARK: v44 + gated siege and finish (strike.finish), turret.face_multi, turret.rotate_cover."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(V49, MARK))


class Player(_Base):
    pass
