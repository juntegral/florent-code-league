from botcore import make_player
from config import merged
from entries import *  # noqa: F401,F403

# identity reference of arm A without markers (experiments/2026-11-22-v14-marks): same as main.py with debug.mark off
_Base = make_player(merged(plus(ARMA)))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
