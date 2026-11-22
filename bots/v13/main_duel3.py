from botcore import make_player
from config import merged
from entries import *  # noqa: F401,F403

# one switch: v12 SHIP2 + line.duel3
_Base = make_player(merged(plus(SHIP, DUEL3)))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
