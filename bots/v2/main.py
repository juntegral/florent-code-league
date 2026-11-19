from botcore import make_player
from config import DEFAULT

_Base = make_player(DEFAULT)


class Player(_Base):
    """Same behaviour as before: the upload check wants a literal top-level `class Player` in main.py."""
