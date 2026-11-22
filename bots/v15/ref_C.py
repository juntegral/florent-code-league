from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

# identity reference of arm C without markers (experiments/2026-11-22-v14-marks): same as main_armC.py with debug.mark off
_Base = make_player(as_cfg(ARMC))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
