from botcore import make_player
from config import merged
from entries import *  # noqa: F401,F403

# the first candidate of docs/selection-argument-3.md 13.2 G7 (SHIP + turret.verify + turret.hold + line.duel2), kept for the record
_Base = make_player(merged(plus(FIRST)))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
