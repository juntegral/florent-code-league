from botcore import make_player
from config import merged
from entries import *  # noqa: F401,F403

# same settings as main.py, plus the per-unit CPU/error summary lines on stderr
_Base = make_player(merged(plus(V4D, FIRST, REPORT)))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
