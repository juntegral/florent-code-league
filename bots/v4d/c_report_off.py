from botcore import make_player
from config import merged

# development only: main_off.py plus the per-unit CPU/error summary lines on stderr
_Base = make_player(merged({"c3": {"narrow": False}, "spike": {"home_clear": False, "forward": False}, "debug": {"report": True}}))


class Player(_Base):
    """Same behaviour as main_off.py, as a literal `class Player`."""
