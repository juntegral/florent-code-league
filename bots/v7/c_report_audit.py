from botcore import make_player
from config import merged

# development only: the audit entry plus the per-unit CPU/error summary lines on stderr
_Base = make_player(merged({"audit": {"on": True}, "debug": {"report": True}}))


class Player(_Base):
    """Same behaviour as the audit entry, as a literal `class Player`."""
