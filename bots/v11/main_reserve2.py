from botcore import make_player
from config import merged
from entries import *  # noqa: F401,F403

# add-on 3: the first candidate + gate.reserve2
_Base = make_player(merged(plus(FIRST, RESERVE2)))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
