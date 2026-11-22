from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

# v14 upload entry (arm A): SHIP3 + claim.first + claim.contest (docs/selection-argument-7.md 4.5, 13.3)
_Base = make_player(as_cfg(ARMA, MARK))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
