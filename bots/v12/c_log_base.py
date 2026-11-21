from botcore import make_player
from config import merged
from entries import *  # noqa: F401,F403

# development only: every new switch off (v11 SHIP) plus event logging on stderr (diagnosis 1)
_Base = make_player(merged(plus(SHIP, LOG, DEFX)))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
