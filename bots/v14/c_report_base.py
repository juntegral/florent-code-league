from botcore import make_player
from config import merged
from entries import *  # noqa: F401,F403

# every new v14 switch off = v13 SHIP3, with the report lines
_Base = make_player(merged(plus(SHIP, REPORT)))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
