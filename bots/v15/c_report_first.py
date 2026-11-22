from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

# development only: SHIP3 + claim.first alone with the report lines
_Base = make_player(as_cfg(SHIP, FIRSTONLY, REPORT))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
