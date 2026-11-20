from botcore import make_player
from config import merged

# development only: main.py plus event logging on stderr
_Base = make_player(merged({"budget": {"on": True}, "repair": {"on": True}, "debug": {"report": True, "log": True}}))


class Player(_Base):
    """Same behaviour as main.py, as a literal `class Player`."""
