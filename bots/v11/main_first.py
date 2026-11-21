from botcore import make_player
from config import merged
from entries import *  # noqa: F401,F403

# the v11 base: every new switch off = v10's first candidate less gate.reserve
_Base = make_player(merged(plus(FIRST)))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
