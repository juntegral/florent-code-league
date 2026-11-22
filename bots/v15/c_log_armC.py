from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

# development only (scene games): arm C with the event log
_Base = make_player(as_cfg(ARMC, LOG, MARK))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
