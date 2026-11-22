from botcore import make_player
from config import merged
from entries import *  # noqa: F401,F403

# identity reference of arm C without markers (experiments/2026-11-22-v14-marks): same as main_armC.py with debug.mark off
_Base = make_player(merged(plus(ARMC)))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
