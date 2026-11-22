from botcore import make_player
from config import merged
from entries import *  # noqa: F401,F403

# development only (scene games): main_avoid.py with the event log
_Base = make_player(merged(plus(SHIP, AVOID, LOG)))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
