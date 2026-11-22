from botcore import make_player
from config import merged
from entries import *  # noqa: F401,F403
import diag_hooks  # noqa: F401  (V3HOLD lines)

# development only (experiments/2026-11-22-switch-diag): SHIP3 + event log (upload behaviour)
_Base = make_player(merged(plus(SHIP3, LOG)))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
