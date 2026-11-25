"""SHIP3D + line.hold C1n ("chain": selection-argument-9 8 W3, dec_line) + the decision log. A switch entry; not an
upload entry until judged (experiments/2026-11-25-build-c1n-e3)."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(SHIP3D, HOLDN, MARK))


class Player(_Base):
    pass
