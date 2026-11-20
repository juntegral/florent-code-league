from botcore import make_player
from config import merged

# candidate entry: one item of the spike axis only (loop/queue.md 11-13); main_off.py has none of them (= v3 + v4b ECO)
_Base = make_player(merged({"c3": {"narrow": False}, "spike": {"home_clear": False, "forward": False}}))


class Player(_Base):
    """Same skeleton as main.py, as a literal `class Player`."""
