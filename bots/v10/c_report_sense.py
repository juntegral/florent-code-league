from botcore import make_player
from config import merged
from entries import *  # noqa: F401,F403

# home.sense only (HomeState and the alerts, no action): plays v4d
_Base = make_player(merged(plus(V4D, SENSE, REPORT)))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
