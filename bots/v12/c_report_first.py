from botcore import make_player
from config import merged
from entries import *  # noqa: F401,F403

# the first candidate, plus the report lines (record)
_Base = make_player(merged(plus(FIRST, REPORT)))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
