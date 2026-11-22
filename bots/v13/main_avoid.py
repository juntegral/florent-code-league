from botcore import make_player
from config import merged
from entries import *  # noqa: F401,F403

# one switch: v12 SHIP2 + chain.avoid (+ chain.duel_pay)
_Base = make_player(merged(plus(SHIP, AVOID)))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
