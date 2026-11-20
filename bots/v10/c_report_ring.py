from botcore import make_player
from config import merged
from entries import *  # noqa: F401,F403

# the first candidate + ring.hold
_Base = make_player(merged(plus(V4D, FIRST, RING, REPORT)))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
