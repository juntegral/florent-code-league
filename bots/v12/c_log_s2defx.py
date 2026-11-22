from botcore import make_player
from config import merged
from entries import *  # noqa: F401,F403

# development only: SHIP2 plus the event log and the diagnosis-1 events
_Base = make_player(merged(plus(SHIP2, LOG, DEFX)))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
