from botcore import make_player
from config import merged

# development only: same behaviour as main.py plus event logging on stderr
_Base = make_player(merged({"audit": {"on": True}, "repair": {"on": True}, "rush": {"on": True}, "debug": {"report": True, "log": True}}))


class Player(_Base):
    """Same behaviour as before, as a literal `class Player`."""
