from botcore import make_player
from config import merged
from entries import *  # noqa: F401,F403

# every home-cut switch off = v4d (bots/v4d/main.py)
_Base = make_player(merged(plus(V4D)))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
