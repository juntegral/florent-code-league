from botcore import make_player
from config import merged
from entries import *  # noqa: F401,F403

# development only (experiments/2026-11-22-switch-diag): SHIP3 with turret.hold off
_Base = make_player(merged(plus(SHIP3, {"turret": {"hold": False}}, LOG)))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
