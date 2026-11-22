import os

from botcore import make_player
from config import merged
from entries import *  # noqa: F401,F403
import diag_hooks  # noqa: F401  (V3HOLD lines)

# development only (experiments/2026-11-22-switch-diag/placebo.md): SHIP2 + event log + debug.placebo_from taken from the
# environment variable PLACEBO_FROM (unset = None = identical to c_log_ship2); from that round each unit re-seeds its tie-break rng
_pf = os.environ.get("PLACEBO_FROM")
_Base = make_player(merged(plus(SHIP2, LOG, {"debug": {"placebo_from": int(_pf) if _pf else None}})))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
