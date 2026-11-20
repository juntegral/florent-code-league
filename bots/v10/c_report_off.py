from botcore import make_player
from config import merged
from entries import *  # noqa: F401,F403

# main_off.py plus the report lines (= v4d with report lines)
_Base = make_player(merged(plus(V4D, REPORT)))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
