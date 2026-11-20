from botcore import make_player
from config import merged
from entries import *  # noqa: F401,F403

# v10 entry: the first candidate (home.sense + line.heal + line.rebuild + gate.reserve); c_report.py runs the same
_Base = make_player(merged(plus(V4D, FIRST)))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
