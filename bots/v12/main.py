from botcore import make_player
from config import merged
from entries import *  # noqa: F401,F403

# v12 upload entry: SHIP2 = v11 SHIP + turret.hold + line.duel2 (docs/decisions.md af21cc0); c_report.py runs the same
_Base = make_player(merged(plus(SHIP2)))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
