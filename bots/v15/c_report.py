from botcore import make_player
from config import merged
from entries import *  # noqa: F401,F403

# v14 upload entry (arm A) with the report lines: SHIP3 + claim.first + claim.contest
_Base = make_player(merged(plus(ARMA, REPORT, MARK)))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
