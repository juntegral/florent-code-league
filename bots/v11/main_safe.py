from botcore import make_player
from config import merged
from entries import *  # noqa: F401,F403

# add-on 1: the first candidate + spawn.safe
_Base = make_player(merged(plus(FIRST, SAFE)))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
