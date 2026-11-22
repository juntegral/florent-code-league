from botcore import make_player
from config import merged
from entries import *  # noqa: F401,F403

# arm A: SHIP3 + claim.first + claim.contest (docs/selection-argument-7.md 13.3)
_Base = make_player(merged(plus(ARMA, MARK)))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
