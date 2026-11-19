from botcore import make_player
from config import merged

_Base = make_player(merged({'bots': {'eco_n_max': 5}, "debug": {"report": True, "log": True}}))


class Player(_Base):
    """Local candidate (not for upload)."""
