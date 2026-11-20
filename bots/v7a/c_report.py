from botcore import make_player
from config import merged

# same behaviour as main.py, with the per-unit CPU/error summary lines on stderr
_Base = make_player(merged({"debug": {"report": True}}))


class Player(_Base):
    """Same behaviour as main.py, as a literal `class Player`."""
