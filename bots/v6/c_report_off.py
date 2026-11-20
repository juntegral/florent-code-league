from botcore import make_player
from config import merged

# development only: the off entry plus the per-unit CPU/error summary lines on stderr
_Base = make_player(merged({"budget": {"on": False}, "debug": {"report": True}}))


class Player(_Base):
    """Same behaviour as the off entry, as a literal `class Player`."""
