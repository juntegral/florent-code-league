"""V33R + MARK: v32b + line.relink_fix + claim.backoff=30 + claim.far_gate (docs/build-v33r-2026-11-29.md)."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(V33R, MARK))


class Player(_Base):
    pass
