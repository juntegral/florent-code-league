from botcore import make_player
from config import DEFAULT

_Base = make_player(DEFAULT)


class Player(_Base):
    """Same behaviour as bots/v1/main.py. The upload check wants a literal top-level `class Player` in main.py."""
