from botcore import make_player
from config import merged
from entries import *  # noqa: F401,F403

# arm C: SHIP3 + tidef2 (posture.py; docs/selection-argument-7.md 13.2 O11, 13.3)
_Base = make_player(merged(plus(ARMC, MARK)))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
