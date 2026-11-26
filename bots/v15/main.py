from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

# arm A on the v15 code: claim.first + claim.contest + the decision log (docs/selection-argument-7.md 4.5, 13.3). Not an upload entry:
# the v14 upload of arm A (server game 13) was bots/v14's main.py; this file is the platform-name copy the loop's referee compares
# with c_report.py (loop/referee.py), never uploaded from bots/v15
_Base = make_player(as_cfg(ARMA, MARK))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
