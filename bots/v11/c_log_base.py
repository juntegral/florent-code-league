from botcore import make_player
from config import merged
from entries import *  # noqa: F401,F403

# development only: the base plus event logging on stderr (diagnosis 1 runs the base: 5.5)
_Base = make_player(merged(plus(BASE, LOG)))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
