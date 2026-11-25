"""SHIP3D with the report lines (local safety runs only; experiments/2026-11-25-v15-step45)."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(SHIP3D, REPORT))


class Player(_Base):
    pass
