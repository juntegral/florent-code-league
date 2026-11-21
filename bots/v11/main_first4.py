from botcore import make_player
from config import merged
from entries import *  # noqa: F401,F403

# add-on: the first candidate + salvo.first4 (section 13)
_Base = make_player(merged(plus(FIRST, FIRST4)))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
