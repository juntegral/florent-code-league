"""V33S + MARK: V32B + line.relink_fix + claim.backoff=30 (V33R without claim.far_gate)."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(V33S, MARK))


class Player(_Base):
    pass
