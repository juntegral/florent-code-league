from botcore import make_player
from config import merged
from entries import *  # noqa: F401,F403

# v12 upload entry: FIRST (v11 SHIP + turret.verify + turret.hold + line.duel2, 13.2 G7); c_report.py runs the same
_Base = make_player(merged(plus(FIRST)))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
