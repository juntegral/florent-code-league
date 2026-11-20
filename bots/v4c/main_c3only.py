from botcore import make_player
from config import merged

# candidate entry: only one of C6 / C3 (docs/strategy-v4.md 3, steps 2 and 3), the other switched off
_Base = make_player(merged({"c6": {"on": False}}))


class Player(_Base):
    """Same skeleton as main.py, as a literal `class Player`."""
