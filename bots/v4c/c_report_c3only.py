from botcore import make_player
from config import merged

# development only: main_c3only.py plus the per-unit CPU/error summary lines on stderr
_Base = make_player(merged({"c6": {"on": False}, "debug": {"report": True}}))


class Player(_Base):
    """Same behaviour as main_c3only.py, as a literal `class Player`."""
