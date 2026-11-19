from botcore import make_player
from config import merged

_Base = make_player(merged({'bots': {'eco_n_max': 3, 'n_open': 3}}))


class Player(_Base):
    """Local candidate (not for upload)."""
