from botcore import make_player
from config import merged
from entries import *  # noqa: F401,F403

# add-on 2: the first candidate + home.replace
_Base = make_player(merged(plus(FIRST, REPLACE)))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
