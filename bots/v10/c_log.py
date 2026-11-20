from botcore import make_player
from config import merged
from entries import *  # noqa: F401,F403

# development only: same settings as main.py plus event logging on stderr
_Base = make_player(merged(plus(V4D, FIRST, {'debug': {'report': True, 'log': True}})))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
