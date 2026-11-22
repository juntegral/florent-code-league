from botcore import make_player
from config import merged
from entries import *  # noqa: F401,F403

# arm C with the report lines
_Base = make_player(merged(plus(ARMC, REPORT, MARK)))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
