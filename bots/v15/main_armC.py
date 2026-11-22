from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

# arm C: SHIP3 + tidef2 (posture.py; docs/selection-argument-7.md 13.2 O11, 13.3)
_Base = make_player(as_cfg(ARMC, MARK))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
