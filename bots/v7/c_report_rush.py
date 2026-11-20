from botcore import make_player
from config import merged

# development only: the rush entry plus the per-unit CPU/error summary lines on stderr
_Base = make_player(merged({"rush": {"on": True}, "debug": {"report": True}}))


class Player(_Base):
    """Same behaviour as the rush entry, as a literal `class Player`."""
