from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

# v14 upload entry (arm A) with the report lines: SHIP3 + claim.first + claim.contest
_Base = make_player(as_cfg(ARMA, REPORT, MARK))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
