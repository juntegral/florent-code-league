from botcore import make_player
from config import merged
from entries import *  # noqa: F401,F403

# development only: the first candidate plus event logging on stderr (diagnoses 1 and 2)
_Base = make_player(merged(plus(FIRST, LOG)))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
