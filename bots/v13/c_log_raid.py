from botcore import make_player
from config import merged
from entries import *  # noqa: F401,F403

# add-on (docs/selection-argument-6.md 11): FIRST, RAID, LOG
_Base = make_player(merged(plus(FIRST, RAID, LOG)))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
