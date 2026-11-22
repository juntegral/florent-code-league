from botcore import make_player
from config import merged
from entries import *  # noqa: F401,F403

# v13 first candidate: FIRST = v12 SHIP2 + chain.avoid (+ chain.duel_pay) + line.duel3; c_report.py runs the same
_Base = make_player(merged(plus(FIRST)))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
