from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

# development only (scene games): SHIP3 + claim.first alone with the event log
_Base = make_player(as_cfg(SHIP, FIRSTONLY, LOG))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
