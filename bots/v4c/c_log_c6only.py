from botcore import make_player
from config import merged

# development only: main_c6only.py plus event logging on stderr
_Base = make_player(merged({"c3": {"on": False}, "debug": {"report": True, "log": True}}))


class Player(_Base):
    """Same behaviour as main_c6only.py, as a literal `class Player`."""
