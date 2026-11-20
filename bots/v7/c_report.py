from botcore import make_player
from config import merged

# development only: the main entry plus the per-unit CPU/error summary lines on stderr
_Base = make_player(merged({"audit": {"on": True}, "repair": {"on": True}, "rush": {"on": True}, "debug": {"report": True}}))


class Player(_Base):
    """Same behaviour as the main entry, as a literal `class Player`."""
